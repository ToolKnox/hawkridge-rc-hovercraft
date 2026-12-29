#!/bin/bash
# Mutation check for hover_logic.h: each mutant changes one rule with sed; the host tests must fail for every one.
# Usage: host-tests/mutate.sh [workdir]   (default: ${TMPDIR:-/tmp}/hover-mut; nothing is written next to the sources)
# Copyright (c) 2026 Hawkridge. MIT licence, see firmware/LICENSE.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
SRC=$HERE/../rc_hovercraft
W=${1:-${TMPDIR:-/tmp}/hover-mut}
mkdir -p "$W"
cp "$SRC/config.h" "$SRC/pins.h" "$W/"

esc() { printf '%s' "$1" | sed -e 's/[]\/$*.^[]/\\&/g'; }
escr() { printf '%s' "$1" | sed -e 's/[\/&]/\\&/g'; }

killed=0
total=0
mut() {  # name, exact one-line text, replacement
  local name=$1 a=$2 b=$3 n
  total=$((total + 1))
  n=$(grep -cF -- "$a" "$SRC/hover_logic.h")
  if [ "$n" != 1 ]; then
    echo "$name: PATTERN FOUND $n TIMES (script error)"
    return
  fi
  sed -e "s/$(esc "$a")/$(escr "$b")/" "$SRC/hover_logic.h" > "$W/hover_logic.h"
  if cmp -s "$SRC/hover_logic.h" "$W/hover_logic.h"; then
    echo "$name: NOT APPLIED (script error)"
    return
  fi
  if ! g++ -std=c++11 -O1 -I"$W" -o "$W/t" "$HERE/test_hover_logic.cpp" 2> "$W/cc.log"; then
    echo "$name: killed (does not compile)"
    killed=$((killed + 1))
    return
  fi
  local res last
  res=$(timeout 60 "$W/t" 2>&1)
  local rc=$?
  last=$(printf '%s\n' "$res" | tail -1)
  if [ $rc -ne 0 ]; then
    echo "$name: killed ($last)"
    killed=$((killed + 1))
  else
    echo "$name: SURVIVED ($last)"
  fi
}

# pulse maths and limits
mut "duty not rounded" "return (us * (1u << PWM_BITS) + FRAME_US / 2) / FRAME_US;" "return (us * (1u << PWM_BITS)) / FRAME_US;"
mut "lift cap 90 %" "return (uint16_t)(on ? ESC_MIN_US + LIFT_CAP_PCT * 10u : ESC_MIN_US);" "return (uint16_t)(on ? ESC_MIN_US + 90 * 10u : ESC_MIN_US);"
mut "thrust cap ignored" "return (uint16_t)(ESC_MIN_US + (uint32_t)pct * THRUST_CAP_PCT * 10u / 100u);" "return (uint16_t)(ESC_MIN_US + (uint32_t)pct * 10u);"
mut "thrust slider not clamped" "pct = clampI(pct, 0, 100);" "(void)0;"
mut "rudder window not clamped" "return (uint16_t)clampI(v, RUD_MIN_US, RUD_MAX_US);" "return (uint16_t)v;"
mut "trim not clamped" "trim = clampI(trim, -TRIM_MAX_US, TRIM_MAX_US);" "(void)0;"
mut "rudder reverse ignored" "if (reverse) steer = -steer;" "(void)reverse;"
mut "divider ratio wrong" "return pinMv * (DIV_TOP_OHM + DIV_BOT_OHM) / DIV_BOT_OHM * calPermille / 1000u;" "return pinMv * DIV_TOP_OHM / DIV_BOT_OHM * calPermille / 1000u;"
mut "max instead of median" "return s[2];" "return s[4];"
mut "parseInt takes letters" "if (*s < '0' || *s > '9' || ++n > 10) return false;" "if (++n > 10) return false;"
mut "queryArg prefix match" "if (strncmp(p, key, kl) == 0 && p[kl] == '=') {" "if (strncmp(p, key, kl) == 0) {"
mut "millis wrap" "inline bool reached(uint32_t now, uint32_t t) { return (int32_t)(now - t) >= 0; }" "inline bool reached(uint32_t now, uint32_t t) { return now >= t; }"

# safe boot
mut "boot: attach before LOW" "  h.outLow(PIN_ESC_LIFT);" "  h.attach(PIN_ESC_LIFT); h.outLow(PIN_ESC_LIFT);"
mut "boot: rudder untrimmed" "h.write(PIN_RUDDER, dutyFromUs(rudderCentreUs));" "h.write(PIN_RUDDER, dutyFromUs(RUD_CENTRE_US));"
mut "boot: thrust ESC mid pulse" "h.write(PIN_ESC_THRUST, dutyFromUs(ESC_MIN_US));" "h.write(PIN_ESC_THRUST, dutyFromUs(1500));"
mut "boot hold 1 s" "bootUntil_ = now + BOOT_HOLD_MS;" "bootUntil_ = now + 1000;"
mut "Wi-Fi during boot hold" "out_.apAllowed = state_ != ST_BOOT;" "out_.apAllowed = true;"
mut "commands during boot" "if (state_ == ST_BOOT) {" "if (false) {"
mut "settings: cal not sanitised" "if (set_.cal < CAL_MIN || set_.cal > CAL_MAX) set_.cal = 1000;" "(void)0;"

# ramp
mut "no dt cap" "if (dt > 100) dt = 100;  // a stalled loop must not turn into one big ramp step" "(void)0;"
mut "ramp down slowly" "cur = target;  // down at once" "cur = cur - (cur - target) / 2;  // down at once"
mut "ramp twice as fast" "uint32_t up = cur + RAMP_CUS_PER_MS * dt;" "uint32_t up = cur + RAMP_CUS_PER_MS * dt * 2;"
mut "ramp half as fast" "uint32_t up = cur + RAMP_CUS_PER_MS * dt;" "uint32_t up = cur + RAMP_CUS_PER_MS * dt / 2;"

# link
mut "link loss ignored in flight" "if (!linkActive(now)) {  // link lost while flying" "if (false) {  // link lost while flying"
mut "link loss ignored while landing" "if (!linkActive(now)) {  // link lost while landing" "if (false) {  // link lost while landing"
mut "link timeout 1 s" "return haveCmd_ && now - lastCmdMs_ <= LINK_TIMEOUT_MS;" "return haveCmd_ && now - lastCmdMs_ <= 2 * LINK_TIMEOUT_MS;"
mut "stop keeps motors running" "liftCus_ = thrustCus_ = ESC_MIN_US * 100u;  // stop both motors now" "(void)0;  // stop both motors now"
mut "no LINK_LOST state" "setState(ST_LINK_LOST, R_LINK);  // motors stop this tick; DISARMED on the next one" "setState(ST_DISARMED, R_LINK);"
mut "stale seq accepted (equal)" "if (session && (uint32_t)v[4] <= lastSeq_) {" "if (session && (uint32_t)v[4] < lastSeq_) {"
mut "seq never resets" "bool session = linkActive(now);" "bool session = haveCmd_;"

# arming
mut "first command may arm" "int prevA = session ? lastA_ : 1;" "int prevA = session ? lastA_ : 0;"
mut "no arm edge needed" "} else if (state_ == ST_DISARMED && prevA == 0) {" "} else if (state_ == ST_DISARMED) {"
mut "arm with lift on" "else if (cmdL_ || cmdT_ != 0)" "else if (cmdT_ != 0)"
mut "arm with thrust" "else if (cmdL_ || cmdT_ != 0)" "else if (cmdL_)"
mut "arm below the cut-off" "else if (!battValid_ || packMv_ < CUTOFF_MV)  // arm: pack above the cut-off" "else if (!battValid_)  // arm"
mut "arm during console test" "if (test_ != T_NONE)  // no arming during a console test" "if (false)  // no arming"
mut "landing not disarmed by page" "if (state_ == ST_ARMED || state_ == ST_LOW_BATT) stopTo(now, R_PAGE);" "if (state_ == ST_ARMED) stopTo(now, R_PAGE);"
mut "thrust range 0-200" "v[1] > 100" "v[1] > 200"
mut "steering range -200" "v[2] < -100" "v[2] < -200"

# low battery
mut "low battery after 0.2 s" "} else if (now - lowStart_ >= LOWBATT_HOLD_MS) {" "} else if (now - lowStart_ >= 200) {"
mut "dip timer not reset" "lowTiming_ = false;  // dip over" "(void)0;  // dip over"
mut "landing keeps thrust" "thrustT = ESC_MIN_US * 100u;  // no thrust while landing" "thrustT = thrustTargetUs(cmdT_) * 100u;"
mut "landing drops lift for a tick" "liftT = liftCus_;                // lift starts its 2 s ramp from where it is" "(void)0;"
mut "landing ramp halves at once" "liftCus_ = ESC_MIN_US * 100u + (uint32_t)((uint64_t)span * (LANDING_MS - el) / LANDING_MS);" "liftCus_ = ESC_MIN_US * 100u + (uint32_t)((uint64_t)span * (LANDING_MS - el) / (2 * LANDING_MS));"
mut "landing 8 s" "if (el >= LANDING_MS) {" "if (el >= 4 * LANDING_MS) {"
mut "no re-arm latch" "battLatch_ = true;" "(void)0;"
mut "re-arm at the cut-off" "if (battLatch_ && battValid_ && packMv_ >= REARM_MV) battLatch_ = false;" "if (battLatch_ && battValid_ && packMv_ >= CUTOFF_MV) battLatch_ = false;"
mut "battery sampled every 1 ms" "nextSample_ += VBAT_SAMPLE_MS;" "nextSample_ += 1;"
mut "battery valid after 1 sample" "if (nSamples_ == 5) {" "if (nSamples_ >= 1) {"
mut "calibration not applied" "packMv_ = rawPackMv_ * set_.cal / 1000u;  // calibrated reading" "packMv_ = rawPackMv_;  // calibrated reading"

# rudder in states
mut "rudder ignores steering" "out_.rudderUs = rudderUs(cmdS_, set_.trim, set_.reverse);" "out_.rudderUs = rudderUs(0, set_.trim, set_.reverse);"
mut "rudder follows steering disarmed" "      out_.rudderUs = rudderUs(0, set_.trim, set_.reverse);" "      out_.rudderUs = rudderUs(cmdS_, set_.trim, set_.reverse);"

# console
mut "password min length" "if (n < (size_t)PW_MIN || n > (size_t)PW_MAX) return false;" "if (n > (size_t)PW_MAX) return false;"
mut "password with spaces" "if (p[i] < 0x21 || p[i] > 0x7e) return false;  // printable, no spaces" "if (p[i] < 0x20 || p[i] > 0x7e) return false;"
mut "password echoed" 'setReply("OK wifi password stored, access point starting");  // never echo the password' 'snprintf(reply_, sizeof(reply_), "OK wifi %s", p);'
mut "trim range 200" "if (x < -TRIM_MAX_US || x > TRIM_MAX_US) {" "if (x < -TRIM_MAX_US || x > 2 * TRIM_MAX_US) {"
mut "vcal factor unchecked" "if (c < CAL_MIN || c > CAL_MAX) {" "if (c < CAL_MIN || c > 3000) {"
mut "vcal without a pack" "} else if (!battValid_ || rawPackMv_ < 3000) {" "} else if (!battValid_) {"
mut "long line truncated silently" "lineOverflow_ = true;" "lineLen_ = 0;"

# console tests
mut "servo sweep stops at centre" "if (e < 2 * S) return (uint16_t)(hi - (hi - lo) * (e - S) / S);" "if (e < 2 * S) return (uint16_t)(hi - (hi - c) * (e - S) / S);"
mut "servo test while armed" "if (state_ != ST_DISARMED) {  // servo test only while disarmed" "if (false) {  // servo test"
mut "esc test while armed" "if (state_ != ST_DISARMED) {  // esc test only while disarmed" "if (false) {  // esc test"
mut "esc test without noprops" "test_ = T_ESC_CONFIRM;" "test_ = T_ESC_RUN;"
mut "esc test at 50 %" "liftT = TEST_ESC_US * 100u;" "liftT = 1500 * 100u;"
mut "esc test both motors" "thrustT = TEST_ESC_US * 100u;" "thrustT = TEST_ESC_US * 100u; liftT = TEST_ESC_US * 100u;"
mut "esc test ignores the pack" "if (!battValid_ || packMv_ < CUTOFF_MV) {  // pack sagged during the test" "if (false) {  // pack sagged"
mut "line does not stop a test" "if (test_ != T_NONE) {  // any line stops a running test" "if (false) {  // any line"
mut "armed LED green" "case ST_ARMED: r = 1; break;" "case ST_ARMED: g = 1; break;"

echo "$killed/$total mutants killed"
[ "$killed" = "$total" ]
