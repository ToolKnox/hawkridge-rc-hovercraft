// RC hovercraft - all behaviour, hardware-free (docs/firmware-spec.md). Shared by rc_hovercraft.ino and host-tests/.
// Copyright (c) 2026 Hawkridge. MIT licence, see firmware/LICENSE.
//
// Craft::tick(now, vbatPinMv) runs every TICK_MS and returns the three pulse widths and the LED colour. Commands come
// from the phone page (Craft::api) and the USB console (Craft::feed). The .ino only moves values between this class
// and the pins, the ADC, Wi-Fi and Preferences.
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "config.h"
#include "pins.h"

namespace hov {

// ---------------------------------------------------------------- helpers
inline bool reached(uint32_t now, uint32_t t) { return (int32_t)(now - t) >= 0; }

inline int32_t clampI(int32_t v, int32_t lo, int32_t hi) { return v < lo ? lo : (v > hi ? hi : v); }

// LEDC duty for a pulse width at PWM_HZ / PWM_BITS (rounded).
inline uint32_t dutyFromUs(uint32_t us) { return (us * (1u << PWM_BITS) + FRAME_US / 2) / FRAME_US; }

inline uint16_t liftTargetUs(bool on) { return (uint16_t)(on ? ESC_MIN_US + LIFT_CAP_PCT * 10u : ESC_MIN_US); }

// Thrust slider 0-100 % maps onto 0 .. THRUST_CAP_PCT of the span (slider 100 % = 1800 us).
inline uint16_t thrustTargetUs(int32_t pct) {
  pct = clampI(pct, 0, 100);
  return (uint16_t)(ESC_MIN_US + (uint32_t)pct * THRUST_CAP_PCT * 10u / 100u);
}

// Steering -100..100 % -> rudder pulse round the trimmed centre, always inside the +-35 degree window.
inline uint16_t rudderUs(int32_t steer, int32_t trim, bool reverse) {
  steer = clampI(steer, -100, 100);
  trim = clampI(trim, -TRIM_MAX_US, TRIM_MAX_US);
  if (reverse) steer = -steer;
  int32_t v = (int32_t)RUD_CENTRE_US + trim + steer * (int32_t)RUD_THROW_US / 100;
  return (uint16_t)clampI(v, RUD_MIN_US, RUD_MAX_US);
}

// Pack voltage from the divider's pin voltage and a calibration factor in permille.
inline uint32_t packMv(uint32_t pinMv, uint32_t calPermille) {
  return pinMv * (DIV_TOP_OHM + DIV_BOT_OHM) / DIV_BOT_OHM * calPermille / 1000u;
}

inline uint16_t median5(const uint16_t* in) {
  uint16_t s[5];
  memcpy(s, in, sizeof(s));
  for (int i = 1; i < 5; i++)
    for (int j = i; j > 0 && s[j - 1] > s[j]; j--) {
      uint16_t t = s[j];
      s[j] = s[j - 1];
      s[j - 1] = t;
    }
  return s[2];
}

// Strict decimal integer: optional '-', 1..10 digits, nothing else.
inline bool parseInt(const char* s, int64_t& out) {
  if (!s || !*s) return false;
  bool neg = false;
  if (*s == '-') {
    neg = true;
    s++;
  }
  int n = 0;
  int64_t v = 0;
  for (; *s; s++) {
    if (*s < '0' || *s > '9' || ++n > 10) return false;
    v = v * 10 + (*s - '0');
  }
  if (n == 0) return false;
  out = neg ? -v : v;
  return true;
}

// Value of key in "a=1&b=2" (no URL decoding: every command value is a plain number).
inline bool queryArg(const char* q, const char* key, char* out, size_t n) {
  size_t kl = strlen(key);
  const char* p = q;
  while (p && *p) {
    if (strncmp(p, key, kl) == 0 && p[kl] == '=') {
      p += kl + 1;
      size_t i = 0;
      while (*p && *p != '&') {
        if (i + 1 >= n) return false;
        out[i++] = *p++;
      }
      out[i] = 0;
      return true;
    }
    p = strchr(p, '&');
    if (p) p++;
  }
  return false;
}

// ---------------------------------------------------------------- safe boot
// First thing in setup(): all three pins LOW, then attach LEDC (Arduino-ESP32 3.x ledcAttach starts at duty 0, so
// the pin stays LOW), then the stop pulse on both ESCs and the trimmed centre on the rudder. No other pulse first.
template <class H>
void safeBoot(H& h, uint16_t rudderCentreUs) {
  h.outLow(PIN_ESC_LIFT);
  h.outLow(PIN_ESC_THRUST);
  h.outLow(PIN_RUDDER);
  h.attach(PIN_ESC_LIFT);
  h.write(PIN_ESC_LIFT, dutyFromUs(ESC_MIN_US));
  h.attach(PIN_ESC_THRUST);
  h.write(PIN_ESC_THRUST, dutyFromUs(ESC_MIN_US));
  h.attach(PIN_RUDDER);
  h.write(PIN_RUDDER, dutyFromUs(rudderCentreUs));
}

// ---------------------------------------------------------------- craft
enum State { ST_BOOT, ST_DISARMED, ST_ARMED, ST_LINK_LOST, ST_LOW_BATT };
enum Reason { R_NONE, R_BOOT, R_PAGE, R_LINK, R_LOWBATT };
enum Test { T_NONE, T_SERVO, T_ESC_CONFIRM, T_ESC_RUN };

static const uint8_t SAVE_SETTINGS = 1;
static const uint8_t SAVE_WIFI = 2;

struct Settings {
  int16_t trim = 0;       // us
  uint16_t cal = 1000;    // permille
  bool reverse = false;   // rudder direction
  uint8_t ledPin = LED_PIN_DEF;
  char pw[PW_MAX + 1] = {0};
};

struct Outputs {
  uint16_t liftUs = ESC_MIN_US;
  uint16_t thrustUs = ESC_MIN_US;
  uint16_t rudderUs = RUD_CENTRE_US;
  uint8_t r = 0, g = 0, b = 0;
  bool apAllowed = false;  // Wi-Fi only after the boot hold
};

inline const char* stateName(State s) {
  switch (s) {
    case ST_BOOT: return "BOOT";
    case ST_DISARMED: return "DISARMED";
    case ST_ARMED: return "ARMED";
    case ST_LINK_LOST: return "LINK_LOST";
    case ST_LOW_BATT: return "LOW_BATT";
  }
  return "?";
}

inline const char* reasonName(Reason r) {
  switch (r) {
    case R_NONE: return "";
    case R_BOOT: return "boot";
    case R_PAGE: return "disarmed";
    case R_LINK: return "link lost";
    case R_LOWBATT: return "low battery";
  }
  return "";
}

class Craft {
 public:
  void begin(uint32_t now, const Settings& s) {
    set_ = s;
    set_.trim = (int16_t)clampI(set_.trim, -TRIM_MAX_US, TRIM_MAX_US);
    if (set_.cal < CAL_MIN || set_.cal > CAL_MAX) set_.cal = 1000;
    if (set_.ledPin != LED_PIN_DEF && set_.ledPin != LED_PIN_ALT) set_.ledPin = LED_PIN_DEF;
    if (!pwValid(set_.pw)) set_.pw[0] = 0;
    state_ = ST_BOOT;
    reason_ = R_BOOT;
    bootUntil_ = now + BOOT_HOLD_MS;
    lastTick_ = now;
    nextSample_ = now;
    nSamples_ = 0;
    battValid_ = false;
    liftCus_ = thrustCus_ = ESC_MIN_US * 100u;
    haveCmd_ = false;
    test_ = T_NONE;
    lineLen_ = 0;
    lineOverflow_ = false;
    reply_[0] = event_[0] = 0;
  }

  const Outputs& tick(uint32_t now, uint16_t vbatPinMv) {
    uint32_t dt = now - lastTick_;
    if (dt > 100) dt = 100;  // a stalled loop must not turn into one big ramp step
    lastTick_ = now;
    sampleBattery(now, vbatPinMv);
    if (battLatch_ && battValid_ && packMv_ >= REARM_MV) battLatch_ = false;

    uint32_t liftT = ESC_MIN_US * 100u, thrustT = ESC_MIN_US * 100u;
    switch (state_) {
      case ST_BOOT:
        if (reached(now, bootUntil_)) setState(ST_DISARMED, R_BOOT);
        break;
      case ST_ARMED:
        if (!linkActive(now)) {  // link lost while flying
          stopTo(now, R_LINK);
          break;
        }
        if (battValid_ && packMv_ < CUTOFF_MV) {
          if (!lowTiming_) {
            lowTiming_ = true;
            lowStart_ = now;
          } else if (now - lowStart_ >= LOWBATT_HOLD_MS) {
            battLatch_ = true;
            landStart_ = now;
            landFromCus_ = liftCus_;
            thrustCus_ = ESC_MIN_US * 100u;  // thrust 0 at once
            liftT = liftCus_;                // lift starts its 2 s ramp from where it is
            setState(ST_LOW_BATT, R_LOWBATT);
            break;
          }
        } else {
          lowTiming_ = false;  // dip over
        }
        liftT = liftTargetUs(cmdL_) * 100u;
        thrustT = thrustTargetUs(cmdT_) * 100u;
        break;
      case ST_LOW_BATT: {
        if (!linkActive(now)) {  // link lost while landing
          stopTo(now, R_LINK);
          break;
        }
        uint32_t el = now - landStart_;
        if (el >= LANDING_MS) {
          stopTo(now, R_LOWBATT);
          break;
        }
        uint32_t span = landFromCus_ - ESC_MIN_US * 100u;
        liftCus_ = ESC_MIN_US * 100u + (uint32_t)((uint64_t)span * (LANDING_MS - el) / LANDING_MS);
        liftT = liftCus_;
        thrustT = ESC_MIN_US * 100u;  // no thrust while landing
        break;
      }
      case ST_LINK_LOST:
        setState(ST_DISARMED, R_LINK);
        break;
      case ST_DISARMED:
        testTargets(now, liftT, thrustT);
        break;
    }
    ramp(liftCus_, liftT, dt);
    ramp(thrustCus_, thrustT, dt);

    out_.liftUs = (uint16_t)(liftCus_ / 100u);
    out_.thrustUs = (uint16_t)(thrustCus_ / 100u);
    if (state_ == ST_ARMED || state_ == ST_LOW_BATT)
      out_.rudderUs = rudderUs(cmdS_, set_.trim, set_.reverse);
    else if (test_ == T_SERVO)
      out_.rudderUs = servoSweepUs(now - testStart_);
    else
      out_.rudderUs = rudderUs(0, set_.trim, set_.reverse);
    out_.apAllowed = state_ != ST_BOOT;
    led(now);
    return out_;
  }

  // ---- phone page: GET /cmd?l=0|1&t=0..100&s=-100..100&a=0|1&seq=n and GET /state
  const char* api(uint32_t now, const char* path, const char* query) {
    msg_ = "";
    if (strcmp(path, "/state") == 0) {
      code_ = 200;
    } else if (strcmp(path, "/cmd") == 0) {
      code_ = command(now, query);
    } else {
      code_ = 404;
      msg_ = "not found";
    }
    json(now);
    return api_;
  }
  int apiCode() const { return code_; }

  // ---- USB console, one character at a time
  void feed(uint32_t now, char c) {
    if (c == '\r' || c == '\n') {
      if (lineOverflow_) {
        lineOverflow_ = false;
        lineLen_ = 0;
        setReply("ERR line too long");
        return;
      }
      line_[lineLen_] = 0;
      bool empty = lineLen_ == 0;
      lineLen_ = 0;
      if (!empty) runLine(now, line_);
      return;
    }
    if (lineLen_ >= LINE_MAX_CHARS) {
      lineOverflow_ = true;
      return;
    }
    line_[lineLen_++] = c;
  }

  const char* reply() const { return reply_[0] ? reply_ : nullptr; }
  void clearReply() { reply_[0] = 0; }
  const char* event() const { return event_[0] ? event_ : nullptr; }
  void clearEvent() { event_[0] = 0; }
  uint8_t takeSave() {
    uint8_t b = save_;
    save_ = 0;
    return b;
  }

  State state() const { return state_; }
  Reason reason() const { return reason_; }
  Test test() const { return test_; }
  uint32_t pack() const { return packMv_; }
  bool battValid() const { return battValid_; }
  bool battLatch() const { return battLatch_; }
  bool linkActive(uint32_t now) const { return haveCmd_ && now - lastCmdMs_ <= LINK_TIMEOUT_MS; }
  const Settings& settings() const { return set_; }
  uint32_t lastSeq() const { return lastSeq_; }

  static bool pwValid(const char* p) {
    size_t n = strlen(p);
    if (n < (size_t)PW_MIN || n > (size_t)PW_MAX) return false;
    for (size_t i = 0; i < n; i++)
      if (p[i] < 0x21 || p[i] > 0x7e) return false;  // printable, no spaces
    return true;
  }

 private:
  static void ramp(uint32_t& cur, uint32_t target, uint32_t dt) {
    if (target <= cur) {
      cur = target;  // down at once
    } else {
      uint32_t up = cur + RAMP_CUS_PER_MS * dt;
      cur = up < target ? up : target;
    }
  }

  void setState(State s, Reason r) {
    state_ = s;
    reason_ = r;
    lowTiming_ = false;
    snprintf(event_, sizeof(event_), "state %s%s%s%s", stateName(s), r != R_NONE ? " (" : "", reasonName(r),
             r != R_NONE ? ")" : "");
  }

  void stopTo(uint32_t now, Reason r) {
    (void)now;
    liftCus_ = thrustCus_ = ESC_MIN_US * 100u;  // stop both motors now
    if (r == R_LINK && state_ != ST_LINK_LOST) {
      setState(ST_LINK_LOST, R_LINK);  // motors stop this tick; DISARMED on the next one
      return;
    }
    setState(ST_DISARMED, r);
  }

  void sampleBattery(uint32_t now, uint16_t pinMv) {
    if (!reached(now, nextSample_)) return;
    nextSample_ += VBAT_SAMPLE_MS;
    if (!reached(nextSample_, now)) nextSample_ = now + VBAT_SAMPLE_MS;  // far behind: resync
    samples_[sampleIdx_] = pinMv;
    sampleIdx_ = (uint8_t)((sampleIdx_ + 1) % 5);
    if (nSamples_ < 5) nSamples_++;
    if (nSamples_ == 5) {
      rawPackMv_ = packMv(median5(samples_), 1000);
      packMv_ = rawPackMv_ * set_.cal / 1000u;  // calibrated reading
      battValid_ = true;
    }
  }

  uint16_t servoSweepUs(uint32_t el) const {
    // centre -> +35 deg -> -35 deg -> centre, one segment per TEST_SERVO_SEG_MS
    int32_t c = RUD_CENTRE_US, hi = RUD_MAX_US, lo = RUD_MIN_US, S = (int32_t)TEST_SERVO_SEG_MS;
    int32_t e = (int32_t)el;
    if (e < S) return (uint16_t)(c + (hi - c) * e / S);
    if (e < 2 * S) return (uint16_t)(hi - (hi - lo) * (e - S) / S);
    if (e < 3 * S) return (uint16_t)(lo + (c - lo) * (e - 2 * S) / S);
    return (uint16_t)c;
  }

  void testTargets(uint32_t now, uint32_t& liftT, uint32_t& thrustT) {
    uint32_t el = now - testStart_;
    if (test_ == T_SERVO && el >= 3 * TEST_SERVO_SEG_MS) {
      test_ = T_NONE;
      snprintf(event_, sizeof(event_), "test servo done");
    } else if (test_ == T_ESC_CONFIRM && el >= TEST_ESC_CONFIRM_MS) {
      test_ = T_NONE;
      snprintf(event_, sizeof(event_), "test esc cancelled (no answer)");
    } else if (test_ == T_ESC_RUN) {
      if (!battValid_ || packMv_ < CUTOFF_MV) {  // pack sagged during the test
        test_ = T_NONE;
        liftCus_ = thrustCus_ = ESC_MIN_US * 100u;
        snprintf(event_, sizeof(event_), "test esc stopped: battery low");
      } else if (el < TEST_ESC_RUN_MS) {
        liftT = TEST_ESC_US * 100u;
      } else if (el < TEST_ESC_RUN_MS + TEST_ESC_GAP_MS) {
        liftCus_ = ESC_MIN_US * 100u;
      } else if (el < 2 * TEST_ESC_RUN_MS + TEST_ESC_GAP_MS) {
        thrustT = TEST_ESC_US * 100u;
      } else {
        test_ = T_NONE;
        snprintf(event_, sizeof(event_), "test esc done");
      }
    }
  }

  void led(uint32_t now) {
    uint8_t r = 0, g = 0, b = 0;
    bool blink = ((now / 250u) & 1u) != 0;
    switch (state_) {
      case ST_BOOT: r = g = 1; break;
      case ST_ARMED: r = 1; break;
      case ST_LINK_LOST: r = 1; break;
      case ST_LOW_BATT: r = b = blink ? 1 : 0; break;
      case ST_DISARMED:
        if (test_ != T_NONE) {
          b = 1;
        } else if (battLatch_ || (battValid_ && packMv_ < REARM_MV)) {
          r = 1;
          g = blink ? 1 : 0;
        } else {
          g = 1;
        }
        break;
    }
    out_.r = (uint8_t)(r * LED_LEVEL);
    out_.g = (uint8_t)(g * LED_LEVEL);
    out_.b = (uint8_t)(b * LED_LEVEL);
  }

  int command(uint32_t now, const char* q) {
    if (state_ == ST_BOOT) {
      msg_ = "booting";
      return 503;
    }
    const char* keys[5] = {"l", "t", "s", "a", "seq"};
    int64_t v[5];
    for (int i = 0; i < 5; i++) {
      char buf[16];
      if (!queryArg(q, keys[i], buf, sizeof(buf)) || !parseInt(buf, v[i])) {
        msg_ = "bad command";
        return 400;
      }
    }
    if (v[0] < 0 || v[0] > 1 || v[1] < 0 || v[1] > 100 || v[2] < -100 || v[2] > 100 || v[3] < 0 || v[3] > 1 ||
        v[4] < 0 || v[4] > 2147483647) {
      msg_ = "out of range";
      return 400;
    }
    bool session = linkActive(now);
    if (session && (uint32_t)v[4] <= lastSeq_) {
      msg_ = "stale";
      return 409;
    }
    // accepted: refresh the link
    int prevA = session ? lastA_ : 1;  // the first command of a new session never arms (needs a 0 -> 1 edge)
    haveCmd_ = true;
    lastCmdMs_ = now;
    lastSeq_ = (uint32_t)v[4];
    lastA_ = (int)v[3];
    cmdL_ = v[0] == 1;
    cmdT_ = (int32_t)v[1];
    cmdS_ = (int32_t)v[2];
    if (v[3] == 0) {
      if (state_ == ST_ARMED || state_ == ST_LOW_BATT) stopTo(now, R_PAGE);
    } else if (state_ == ST_DISARMED && prevA == 0) {
      if (test_ != T_NONE)  // no arming during a console test
        msg_ = "arm refused: console test running";
      else if (cmdL_ || cmdT_ != 0)
        msg_ = "arm refused: lift off and thrust 0 first";
      else if (!battValid_ || packMv_ < CUTOFF_MV)  // arm: pack above the cut-off
        msg_ = "arm refused: battery low or not connected";
      else if (battLatch_ && packMv_ < REARM_MV)
        msg_ = "arm refused: charge the pack (7.0 V)";
      else
        setState(ST_ARMED, R_NONE);
    }
    return 200;
  }

  void json(uint32_t now) {
    snprintf(api_, sizeof(api_),
             "{\"state\":\"%s\",\"reason\":\"%s\",\"mv\":%lu,\"warn\":%s,\"link\":%s,\"lift\":%u,\"thrust\":%u,"
             "\"rud\":%u,\"seq\":%lu,\"msg\":\"%s\"}",
             stateName(state_), reasonName(reason_), (unsigned long)(battValid_ ? packMv_ : 0),
             (!battValid_ || packMv_ < REARM_MV) ? "true" : "false", linkActive(now) ? "true" : "false",
             (unsigned)((liftCus_ / 100u - ESC_MIN_US) / 10u), (unsigned)((thrustCus_ / 100u - ESC_MIN_US) / 10u),
             (unsigned)out_.rudderUs, (unsigned long)lastSeq_, msg_);
  }

  void setReply(const char* s) { snprintf(reply_, sizeof(reply_), "%s", s); }

  void runLine(uint32_t now, const char* l) {
    if (test_ == T_ESC_CONFIRM) {
      if (strcmp(l, "noprops") == 0) {
        if (state_ != ST_DISARMED || !battValid_ || packMv_ < CUTOFF_MV) {
          test_ = T_NONE;
          setReply("ERR test esc needs DISARMED and the pack above 6.6 V");
          return;
        }
        test_ = T_ESC_RUN;
        testStart_ = now;
        setReply("OK test esc: lift 10 % for 2 s, pause 1 s, thrust 10 % for 2 s (any line stops)");
      } else {
        test_ = T_NONE;
        setReply("test esc cancelled");
      }
      return;
    }
    if (test_ != T_NONE) {  // any line stops a running test
      test_ = T_NONE;
      liftCus_ = thrustCus_ = ESC_MIN_US * 100u;
      setReply("test stopped");
      return;
    }
    int64_t x;
    if (strcmp(l, "help") == 0) {
      setReply("commands: status, wifi <password>|off, trim <us>, vcal <mV>, rudder normal|reverse, led 38|48, "
               "test servo, test esc, help");
    } else if (strcmp(l, "status") == 0) {
      snprintf(reply_, sizeof(reply_),
               "state %s%s%s, pack %lu mV%s, link %s, lift %u us, thrust %u us, rudder %u us, trim %d us, "
               "cal %u, rudder %s, led GPIO%u, wifi %s",
               stateName(state_), reason_ != R_NONE ? " " : "", reasonName(reason_),
               (unsigned long)(battValid_ ? packMv_ : 0), battLatch_ ? " (low-battery lock)" : "",
               linkActive(now) ? "ok" : "none", (unsigned)out_.liftUs, (unsigned)out_.thrustUs,
               (unsigned)out_.rudderUs, (int)set_.trim, (unsigned)set_.cal, set_.reverse ? "reverse" : "normal",
               (unsigned)set_.ledPin, set_.pw[0] ? "set" : "not set");
    } else if (strncmp(l, "wifi ", 5) == 0) {
      const char* p = l + 5;
      if (strcmp(p, "off") == 0) {
        set_.pw[0] = 0;
        save_ |= SAVE_WIFI;
        setReply("OK wifi off");
      } else if (pwValid(p)) {
        snprintf(set_.pw, sizeof(set_.pw), "%s", p);
        save_ |= SAVE_WIFI;
        setReply("OK wifi password stored, access point starting");  // never echo the password
      } else {
        setReply("ERR password: 8-63 characters, no spaces");
      }
    } else if (strncmp(l, "trim ", 5) == 0 && parseInt(l + 5, x)) {
      if (x < -TRIM_MAX_US || x > TRIM_MAX_US) {
        setReply("ERR trim -100..100 us");
      } else {
        set_.trim = (int16_t)x;
        save_ |= SAVE_SETTINGS;
        snprintf(reply_, sizeof(reply_), "OK trim %d us (centre %u us)", (int)set_.trim,
                 (unsigned)rudderUs(0, set_.trim, set_.reverse));
      }
    } else if (strncmp(l, "vcal ", 5) == 0 && parseInt(l + 5, x)) {
      if (x < VCAL_MIN_MV || x > VCAL_MAX_MV) {
        setReply("ERR vcal 5000..9000 mV (the pack voltage read on a multimeter)");
      } else if (!battValid_ || rawPackMv_ < 3000) {
        setReply("ERR no pack reading (plug the pack in)");
      } else {
        uint32_t c = (uint32_t)x * 1000u / rawPackMv_;
        if (c < CAL_MIN || c > CAL_MAX) {
          snprintf(reply_, sizeof(reply_), "ERR factor %lu permille outside 800..1200: check the divider",
                   (unsigned long)c);
        } else {
          set_.cal = (uint16_t)c;
          packMv_ = rawPackMv_ * set_.cal / 1000u;
          save_ |= SAVE_SETTINGS;
          snprintf(reply_, sizeof(reply_), "OK cal %u permille, pack %lu mV", (unsigned)set_.cal,
                   (unsigned long)packMv_);
        }
      }
    } else if (strcmp(l, "rudder normal") == 0 || strcmp(l, "rudder reverse") == 0) {
      set_.reverse = l[7] == 'r';
      save_ |= SAVE_SETTINGS;
      snprintf(reply_, sizeof(reply_), "OK rudder %s", set_.reverse ? "reverse" : "normal");
    } else if (strcmp(l, "led 38") == 0 || strcmp(l, "led 48") == 0) {
      set_.ledPin = l[4] == '3' ? LED_PIN_DEF : LED_PIN_ALT;
      save_ |= SAVE_SETTINGS;
      snprintf(reply_, sizeof(reply_), "OK status LED on GPIO%u", (unsigned)set_.ledPin);
    } else if (strcmp(l, "test servo") == 0) {
      if (state_ != ST_DISARMED) {  // servo test only while disarmed
        setReply("ERR test servo only while DISARMED");
      } else {
        test_ = T_SERVO;
        testStart_ = now;
        setReply("OK test servo: centre, +35, -35, centre over 3 s");
      }
    } else if (strcmp(l, "test esc") == 0) {
      if (state_ != ST_DISARMED) {  // esc test only while disarmed
        setReply("ERR test esc only while DISARMED");
      } else if (!battValid_ || packMv_ < CUTOFF_MV) {
        setReply("ERR test esc needs the pack above 6.6 V");
      } else {
        test_ = T_ESC_CONFIRM;
        testStart_ = now;
        setReply("PROPS OFF? type noprops within 15 s to spin each motor at 10 % for 2 s (anything else cancels)");
      }
    } else {
      setReply("ERR unknown command (type help)");
    }
  }

  Settings set_;
  Outputs out_;
  State state_ = ST_BOOT;
  Reason reason_ = R_BOOT;
  Test test_ = T_NONE;
  uint32_t bootUntil_ = 0, lastTick_ = 0, testStart_ = 0;
  // link
  bool haveCmd_ = false;
  uint32_t lastCmdMs_ = 0, lastSeq_ = 0;
  int lastA_ = 0;
  bool cmdL_ = false;
  int32_t cmdT_ = 0, cmdS_ = 0;
  // motors (centi-us)
  uint32_t liftCus_ = ESC_MIN_US * 100u, thrustCus_ = ESC_MIN_US * 100u;
  uint32_t landStart_ = 0, landFromCus_ = 0;
  // battery
  uint16_t samples_[5] = {0, 0, 0, 0, 0};
  uint8_t sampleIdx_ = 0, nSamples_ = 0;
  uint32_t nextSample_ = 0, rawPackMv_ = 0, packMv_ = 0, lowStart_ = 0;
  bool battValid_ = false, battLatch_ = false, lowTiming_ = false;
  // console and api
  char line_[LINE_MAX_CHARS + 1];
  int lineLen_ = 0;
  bool lineOverflow_ = false;
  char reply_[300];
  char event_[80];
  char api_[240];
  const char* msg_ = "";
  int code_ = 200;
  uint8_t save_ = 0;
};

}  // namespace hov
