// Host unit tests for hover_logic.h (native g++, no board). Copyright (c) 2026 Hawkridge. MIT licence, see
// firmware/LICENSE.
//
// Comparisons use EQ(a, b) / STREQ(a, b), which evaluate both sides into locals in a fixed order. Building with
// -DHOV_FORCE_RTL evaluates the right side first: the forced-order run must pass too (no test may depend on the
// order in which a compiler evaluates the two sides).
#include <stdio.h>
#include <string.h>

#include <string>
#include <vector>

#include "hover_logic.h"

using namespace hov;

static int checks = 0, fails = 0;

#define CHECK(c)                                                  \
  do {                                                            \
    checks++;                                                     \
    if (!(c)) {                                                   \
      fails++;                                                    \
      printf("FAIL %s:%d CHECK(%s)\n", __FILE__, __LINE__, #c);   \
    }                                                             \
  } while (0)

#ifdef HOV_FORCE_RTL
#define EVAL2(a, b)        \
  auto r_ = (b);           \
  auto l_ = (a);
#else
#define EVAL2(a, b)        \
  auto l_ = (a);           \
  auto r_ = (b);
#endif

#define EQ(a, b)                                                                                             \
  do {                                                                                                       \
    EVAL2(a, b)                                                                                              \
    checks++;                                                                                                \
    if (!(l_ == r_)) {                                                                                       \
      fails++;                                                                                               \
      printf("FAIL %s:%d EQ(%s, %s): %lld != %lld\n", __FILE__, __LINE__, #a, #b, (long long)l_, (long long)r_); \
    }                                                                                                        \
  } while (0)

#define STREQ(a, b)                                                                                          \
  do {                                                                                                       \
    EVAL2(std::string(a), std::string(b))                                                                    \
    checks++;                                                                                                \
    if (l_ != r_) {                                                                                          \
      fails++;                                                                                               \
      printf("FAIL %s:%d STREQ(%s, %s): \"%s\" != \"%s\"\n", __FILE__, __LINE__, #a, #b, l_.c_str(), r_.c_str()); \
    }                                                                                                        \
  } while (0)

#define CONTAINS(hay, needle)                                                                          \
  do {                                                                                                 \
    std::string h_ = (hay);                                                                            \
    checks++;                                                                                          \
    if (h_.find(needle) == std::string::npos) {                                                        \
      fails++;                                                                                         \
      printf("FAIL %s:%d \"%s\" does not contain \"%s\"\n", __FILE__, __LINE__, h_.c_str(), needle);   \
    }                                                                                                  \
  } while (0)

// pin voltage that reads as at least `mv` on the pack (cal 1000)
static uint16_t pinFor(uint32_t mv) { return (uint16_t)((mv * DIV_BOT_OHM + (DIV_TOP_OHM + DIV_BOT_OHM) - 1) / (DIV_TOP_OHM + DIV_BOT_OHM)); }

struct Sim {
  Craft c;
  uint32_t now;
  uint16_t pin;
  uint32_t seq = 0;
  Outputs o;
  int code = 0;
  std::string last;
  explicit Sim(uint32_t start = 1000, uint32_t packMv = 7400, Settings s = Settings()) : now(start), pin(pinFor(packMv)) {
    c.begin(now, s);
    o = c.tick(now, pin);
  }
  void step() {
    now += TICK_MS;
    o = c.tick(now, pin);
  }
  void run(uint32_t ms) {
    for (uint32_t t = 0; t < ms; t += TICK_MS) step();
  }
  std::string api(const char* path, const char* q) {
    last = c.api(now, path, q);
    code = c.apiCode();
    return last;
  }
  int cmd(int l, int t, int s, int a) {
    char q[96];
    snprintf(q, sizeof(q), "l=%d&t=%d&s=%d&a=%d&seq=%lu", l, t, s, a, (unsigned long)++seq);
    api("/cmd", q);
    return code;
  }
  // run ms with the page's 100 ms heartbeat
  void fly(uint32_t ms, int l, int t, int s, int a = 1) {
    for (uint32_t e = 0; e < ms; e += 100) {
      cmd(l, t, s, a);
      run(100);
    }
  }
  void boot() { run(BOOT_HOLD_MS); }
  void arm() {
    cmd(0, 0, 0, 0);
    run(100);
    cmd(0, 0, 0, 1);
  }
  std::string line(const char* l) {
    for (const char* p = l; *p; p++) c.feed(now, *p);
    c.feed(now, '\n');
    std::string r = c.reply() ? c.reply() : "";
    c.clearReply();
    return r;
  }
};

// ---------------------------------------------------------------- helpers
static void testHelpers() {
  EQ(dutyFromUs(1000), 819u);
  EQ(dutyFromUs(1500), 1229u);
  EQ(dutyFromUs(2000), 1638u);
  EQ(FRAME_US, 20000u);
  EQ(liftTargetUs(false), 1000);
  EQ(liftTargetUs(true), 2000);
  EQ(thrustTargetUs(0), 1000);
  EQ(thrustTargetUs(50), 1400);
  EQ(thrustTargetUs(100), 1800);
  EQ(thrustTargetUs(150), 1800);
  EQ(thrustTargetUs(-5), 1000);
  EQ(rudderUs(0, 0, false), 1500);
  EQ(rudderUs(100, 0, false), 1694);
  EQ(rudderUs(-100, 0, false), 1306);
  EQ(rudderUs(50, 0, false), 1597);
  EQ(rudderUs(-50, 0, false), 1403);
  EQ(rudderUs(300, 0, false), 1694);
  EQ(rudderUs(0, 60, false), 1560);
  EQ(rudderUs(0, 150, false), 1600);
  EQ(rudderUs(0, -150, false), 1400);
  EQ(rudderUs(100, 100, false), 1694);
  EQ(rudderUs(-100, -100, false), 1306);
  EQ(rudderUs(100, 0, true), 1306);
  EQ(rudderUs(-40, 0, true), 1577);
  EQ(packMv(1836, 1000), 7399u);
  EQ(packMv(1836, 1100), 8138u);
  EQ(packMv(0, 1000), 0u);
  EQ(packMv(3300, 1200), 15960u);
  uint16_t a[5] = {5, 1, 4, 2, 3};
  EQ(median5(a), 3);
  uint16_t b[5] = {9, 9, 0, 9, 0};
  EQ(median5(b), 9);
  uint16_t m[5] = {0, 2000, 2000, 2000, 4095};
  EQ(median5(m), 2000);
  int64_t x = 0;
  CHECK(parseInt("12", x));
  EQ(x, 12);
  CHECK(parseInt("-100", x));
  EQ(x, -100);
  CHECK(parseInt("2147483647", x));
  EQ(x, 2147483647LL);
  CHECK(!parseInt("", x));
  CHECK(!parseInt("-", x));
  CHECK(!parseInt("1a", x));
  CHECK(!parseInt("+1", x));
  CHECK(!parseInt(" 1", x));
  CHECK(!parseInt("12345678901", x));
  char v[8];
  CHECK(queryArg("l=1&t=20&s=-5", "t", v, sizeof(v)));
  STREQ(v, "20");
  CHECK(queryArg("lt=5&t=7", "t", v, sizeof(v)));
  STREQ(v, "7");
  CHECK(queryArg("seq=9&s=-3", "s", v, sizeof(v)));
  STREQ(v, "-3");
  CHECK(!queryArg("l=1", "t", v, sizeof(v)));
  CHECK(!queryArg("t=123456789", "t", v, sizeof(v)));
  CHECK(Craft::pwValid("abcdefgh"));
  CHECK(!Craft::pwValid("abcdefg"));
  CHECK(!Craft::pwValid("abcd efgh"));
  CHECK(Craft::pwValid(std::string(63, 'x').c_str()));
  CHECK(!Craft::pwValid(std::string(64, 'x').c_str()));
}

// ---------------------------------------------------------------- safe boot (call recorder)
struct Rec {
  std::vector<std::string> calls;
  void outLow(int p) { calls.push_back("low " + std::to_string(p)); }
  void attach(int p) { calls.push_back("attach " + std::to_string(p)); }
  void write(int p, uint32_t d) { calls.push_back("write " + std::to_string(p) + " " + std::to_string(d)); }
};

static void testSafeBoot() {
  Rec r;
  safeBoot(r, rudderUs(0, 40, false));
  const char* want[9] = {"low 4", "low 5", "low 6", "attach 4", "write 4 819", "attach 5", "write 5 819", "attach 6",
                         "write 6 1262"};
  EQ(r.calls.size(), 9u);
  for (size_t i = 0; i < 9 && i < r.calls.size(); i++) STREQ(r.calls[i], want[i]);
  EQ(PIN_ESC_LIFT, 4);
  EQ(PIN_ESC_THRUST, 5);
  EQ(PIN_RUDDER, 6);
  EQ(PIN_VBAT_SENSE, 1);
  EQ(PIN_STATUS_LED, 38);
}

// ---------------------------------------------------------------- boot hold
static void testBoot() {
  Sim s;
  EQ(s.c.state(), ST_BOOT);
  bool held = true, ap = false;
  for (uint32_t t = 0; t + TICK_MS < BOOT_HOLD_MS; t += TICK_MS) {
    s.step();
    held = held && s.o.liftUs == 1000 && s.o.thrustUs == 1000 && s.o.rudderUs == 1500;
    ap = ap || s.o.apAllowed;
  }
  CHECK(held);
  CHECK(!ap);
  EQ(s.c.state(), ST_BOOT);
  EQ(s.cmd(0, 0, 0, 0), 503);
  CONTAINS(s.last, "booting");
  CHECK(!s.c.linkActive(s.now));
  s.step();
  EQ(s.c.state(), ST_DISARMED);
  CHECK(s.o.apAllowed);
  STREQ(s.c.event(), "state DISARMED (boot)");
  // boot uses the stored trim for the centre
  Settings st;
  st.trim = -30;
  Sim t(1000, 7400, st);
  EQ(t.o.rudderUs, 1470);
  EQ(t.c.state(), ST_BOOT);
  // a boot with props spinning is impossible: even an arm edge during boot is refused
  t.cmd(0, 0, 0, 0);
  t.cmd(0, 0, 0, 1);
  t.boot();
  EQ(t.c.state(), ST_DISARMED);
}

// ---------------------------------------------------------------- settings sanitised
static void testSettings() {
  Settings st;
  st.trim = 500;
  st.cal = 50;
  st.ledPin = 7;
  snprintf(st.pw, sizeof(st.pw), "short");
  Sim s(1000, 7400, st);
  EQ(s.c.settings().trim, 100);
  EQ(s.c.settings().cal, 1000);
  EQ(s.c.settings().ledPin, 38);
  EQ(strlen(s.c.settings().pw), 0u);
  Settings st2;
  st2.trim = -500;
  st2.cal = 1300;
  st2.ledPin = 48;
  snprintf(st2.pw, sizeof(st2.pw), "goodpass1");
  Sim t(1000, 7400, st2);
  EQ(t.c.settings().trim, -100);
  EQ(t.c.settings().cal, 1000);
  EQ(t.c.settings().ledPin, 48);
  STREQ(t.c.settings().pw, "goodpass1");
  Settings st3;
  st3.cal = 1100;
  Sim c(1000, 7400, st3);
  c.run(300);
  EQ(c.c.pack(), 8143u);  // stored calibration applies from the first reading
}

// ---------------------------------------------------------------- arming
static void testArming() {
  {  // the first command of a session never arms
    Sim s;
    s.boot();
    EQ(s.cmd(0, 0, 0, 1), 200);
    EQ(s.c.state(), ST_DISARMED);
    s.run(50);
    s.cmd(0, 0, 0, 1);
    EQ(s.c.state(), ST_DISARMED);  // still no 0 -> 1 edge
    s.cmd(0, 0, 0, 0);
    s.cmd(0, 0, 0, 1);
    EQ(s.c.state(), ST_ARMED);
    STREQ(s.c.event(), "state ARMED");
    CONTAINS(s.last, "\"state\":\"ARMED\"");
  }
  {  // lift on refuses arming
    Sim s;
    s.boot();
    s.cmd(0, 0, 0, 0);
    s.cmd(1, 0, 0, 1);
    EQ(s.c.state(), ST_DISARMED);
    CONTAINS(s.last, "lift off and thrust 0 first");
    s.cmd(1, 0, 0, 1);  // holding a=1 does not arm later either
    s.cmd(0, 0, 0, 1);
    EQ(s.c.state(), ST_DISARMED);
  }
  {  // thrust above 0 refuses arming
    Sim s;
    s.boot();
    s.cmd(0, 0, 0, 0);
    s.cmd(0, 1, 0, 1);
    EQ(s.c.state(), ST_DISARMED);
    CONTAINS(s.last, "lift off and thrust 0 first");
  }
  {  // steering does not block arming
    Sim s;
    s.boot();
    s.cmd(0, 0, 0, 0);
    s.cmd(0, 0, 80, 1);
    EQ(s.c.state(), ST_ARMED);
    s.step();
    EQ(s.o.rudderUs, rudderUs(80, 0, false));
  }
  {  // battery below the cut-off, and no pack at all
    Sim s(1000, 6500);
    s.boot();
    s.cmd(0, 0, 0, 0);
    s.cmd(0, 0, 0, 1);
    EQ(s.c.state(), ST_DISARMED);
    CONTAINS(s.last, "battery low");
    Sim u(1000, 0);
    u.boot();
    u.arm();
    EQ(u.c.state(), ST_DISARMED);
    Sim w(1000, 6620);  // just above the cut-off: arming allowed
    w.boot();
    w.arm();
    EQ(w.c.state(), ST_ARMED);
    CONTAINS(w.last, "\"warn\":true");
  }
  {  // no battery reading yet: 5 samples are needed
    Sim s;
    s.run(150);
    CHECK(!s.c.battValid());
    s.run(100);
    CHECK(s.c.battValid());
  }
  {  // page disarm stops both motors at once
    Sim s;
    s.boot();
    s.arm();
    s.fly(3000, 1, 100, 0);
    CHECK(s.o.liftUs > 1500);
    CHECK(s.o.thrustUs > 1500);
    s.cmd(1, 100, 0, 0);
    EQ(s.c.state(), ST_DISARMED);
    CONTAINS(s.last, "\"lift\":0,\"thrust\":0,");  // the reply to the disarm already shows both motors stopped
    s.step();
    EQ(s.o.liftUs, 1000);
    EQ(s.o.thrustUs, 1000);
    EQ(s.o.rudderUs, 1500);
    STREQ(s.c.event(), "state DISARMED (disarmed)");
  }
}

// ---------------------------------------------------------------- link loss
static void testLinkLoss() {
  Sim s;
  s.boot();
  s.arm();
  s.fly(2000, 1, 60, 50);
  CHECK(s.o.liftUs > 1400);
  EQ(s.o.rudderUs, 1597);
  // last command now; the craft keeps flying for 500 ms
  s.cmd(1, 60, 50, 1);
  uint32_t t0 = s.now;
  bool flying = true;
  while (s.now - t0 < LINK_TIMEOUT_MS) {
    s.step();
    flying = flying && s.c.state() == ST_ARMED && s.o.liftUs > 1000;
  }
  CHECK(flying);
  EQ(s.now - t0, 500u);
  s.step();  // 510 ms: stop
  EQ(s.c.state(), ST_LINK_LOST);
  EQ(s.o.liftUs, 1000);
  EQ(s.o.thrustUs, 1000);
  EQ(s.o.rudderUs, 1500);
  s.step();
  EQ(s.c.state(), ST_DISARMED);
  EQ(s.c.reason(), R_LINK);
  CONTAINS(s.api("/state", ""), "\"reason\":\"link lost\"");
  // link returns: the page keeps a=1 and full controls; nothing moves, re-arm needs the edge at zero throttle
  s.cmd(1, 60, 50, 1);
  s.run(100);
  s.cmd(1, 60, 50, 1);
  EQ(s.c.state(), ST_DISARMED);
  s.run(500);
  EQ(s.o.liftUs, 1000);
  s.cmd(0, 0, 0, 0);
  s.cmd(0, 0, 0, 1);
  EQ(s.c.state(), ST_ARMED);
  // rejected commands do not keep the link alive
  Sim r;
  r.boot();
  r.arm();
  r.fly(500, 1, 0, 0);
  uint32_t t1 = r.now;
  while (r.now - t1 < 700) {
    r.api("/cmd", "l=1&t=0&s=0&a=1&seq=1");  // stale
    r.api("/cmd", "l=1&t=200&s=0&a=1&seq=99999");  // out of range
    r.run(50);
  }
  EQ(r.c.state(), ST_DISARMED);
  EQ(r.o.liftUs, 1000);
}

// ---------------------------------------------------------------- caps and soft start
static void testRamp() {
  Sim s;
  s.boot();
  s.arm();
  // lift on: at most 250 us per second up, and not slower
  s.cmd(1, 0, 0, 1);
  uint16_t prev = s.o.liftUs;
  bool rateOk = true;
  uint32_t t0 = s.now;
  uint16_t at1s = 0;
  for (int i = 0; i < 450; i++) {
    if (i % 10 == 0) s.cmd(1, 0, 0, 1);
    s.step();
    int d = (int)s.o.liftUs - (int)prev;
    if (s.o.liftUs < 2000 && (d < 2 || d > 3)) rateOk = false;  // 2.5 us per 10 ms tick
    if (d > 3) rateOk = false;
    prev = s.o.liftUs;
    if (s.now - t0 == 1000) at1s = s.o.liftUs;
  }
  CHECK(rateOk);
  EQ(at1s, 1250);
  EQ(s.o.liftUs, 2000);  // lift cap 100 %
  // thrust slider 100 % -> 80 % cap (1800 us), 3.2 s
  s.fly(3100, 1, 100, 0);
  CHECK(s.o.thrustUs >= 1770 && s.o.thrustUs < 1800);
  s.fly(200, 1, 100, 0);
  EQ(s.o.thrustUs, 1800);
  s.fly(2000, 1, 100, 0);
  EQ(s.o.thrustUs, 1800);
  // down at once
  s.cmd(1, 20, 0, 1);
  s.step();
  EQ(s.o.thrustUs, 1160);
  s.cmd(0, 20, 0, 1);
  s.step();
  EQ(s.o.liftUs, 1000);
  // up again ramps from where it is
  s.cmd(0, 30, 0, 1);
  s.step();
  EQ(s.o.thrustUs, 1162);
  // a stalled loop (5 s between ticks) is one 100 ms ramp step, not a jump
  Sim t;
  t.boot();
  t.arm();
  t.cmd(1, 0, 0, 1);
  t.now += 400;
  t.cmd(1, 0, 0, 1);
  t.o = t.c.tick(t.now, t.pin);
  EQ(t.o.liftUs, 1025);
}

// ---------------------------------------------------------------- low battery landing
static void testLowBattery() {
  Sim s;
  s.boot();
  s.arm();
  s.fly(4000, 1, 100, 30);
  EQ(s.o.liftUs, 2000);
  uint16_t thr = s.o.thrustUs;
  CHECK(thr > 1700);
  s.pin = pinFor(6500);
  // median: needs 3 low samples; then 2 s below the cut-off
  s.fly(1900, 1, 100, 30);
  EQ(s.c.state(), ST_ARMED);
  CHECK(s.o.thrustUs > 1700);
  for (int i = 0; i < 60 && s.c.state() == ST_ARMED; i++) {
    if (i % 10 == 0) s.cmd(1, 100, 30, 1);
    s.step();
  }
  EQ(s.c.state(), ST_LOW_BATT);
  EQ(s.o.thrustUs, 1000);  // thrust 0 at once
  EQ(s.o.liftUs, 2000);    // lift starts its landing ramp from full, no dip
  EQ(s.o.rudderUs, rudderUs(30, 0, false));
  CHECK(s.c.battLatch());
  // lift ramps down over 2 s: about half way after 1 s, never up; thrust stays off
  uint16_t prev = s.o.liftUs;
  bool down = true, noThrust = true;
  uint16_t mid = 0;
  uint32_t t0 = s.now;
  while (s.c.state() == ST_LOW_BATT && s.now - t0 < 3000) {
    if ((s.now - t0) % 100 == 0) s.cmd(1, 100, 30, 1);
    s.step();
    if (s.o.liftUs > prev) down = false;
    if (s.o.thrustUs != 1000) noThrust = false;
    prev = s.o.liftUs;
    if (s.now - t0 == 1000) mid = s.o.liftUs;
  }
  CHECK(down);
  CHECK(noThrust);
  CHECK(mid >= 1450 && mid <= 1560);
  EQ(s.c.state(), ST_DISARMED);
  EQ(s.c.reason(), R_LOWBATT);
  CHECK(s.now - t0 >= 1900 && s.now - t0 <= 2100);
  EQ(s.o.liftUs, 1000);
  EQ(s.o.thrustUs, 1000);
  // re-arm refused until 7.0 V
  s.pin = pinFor(6900);
  s.run(400);
  s.cmd(0, 0, 0, 0);
  s.cmd(0, 0, 0, 1);
  EQ(s.c.state(), ST_DISARMED);
  CONTAINS(s.last, "charge the pack");
  s.pin = pinFor(7000);
  s.run(400);
  CHECK(!s.c.battLatch());
  s.cmd(0, 0, 0, 0);
  s.cmd(0, 0, 0, 1);
  EQ(s.c.state(), ST_ARMED);
  // short dips (1.5 s each) never land the craft
  Sim d;
  d.boot();
  d.arm();
  for (int i = 0; i < 3; i++) {
    d.pin = pinFor(6400);
    d.fly(1500, 1, 50, 0);
    d.pin = pinFor(7400);
    d.fly(500, 1, 50, 0);
  }
  EQ(d.c.state(), ST_ARMED);
  // one bad ADC sample does not move the reading (median of 5)
  Sim m;
  m.boot();
  uint32_t before = m.c.pack();
  m.pin = 0;
  m.run(50);
  m.pin = pinFor(7400);
  m.run(10);
  EQ(m.c.pack(), before);
  // a page disarm during the landing stops the lift at once
  Sim p;
  p.boot();
  p.arm();
  p.fly(4000, 1, 0, 0);
  p.pin = pinFor(6000);
  p.fly(2400, 1, 0, 0);
  EQ(p.c.state(), ST_LOW_BATT);
  p.cmd(1, 0, 0, 0);
  p.step();
  EQ(p.o.liftUs, 1000);
  EQ(p.c.state(), ST_DISARMED);
  // link loss during the landing stops at once too
  Sim q;
  q.boot();
  q.arm();
  q.fly(4000, 1, 0, 0);
  q.pin = pinFor(6000);
  q.fly(2300, 1, 0, 0);
  EQ(q.c.state(), ST_LOW_BATT);
  q.run(600);
  EQ(q.o.liftUs, 1000);
  CHECK(q.c.state() == ST_DISARMED || q.c.state() == ST_LINK_LOST);
  EQ(q.c.reason(), R_LINK);
}

// ---------------------------------------------------------------- command parsing
static void testCommands() {
  Sim s;
  s.boot();
  EQ(s.cmd(0, 0, 0, 0), 200);
  const char* bad[] = {"l=2&t=0&s=0&a=0&seq=50",     "l=0&t=101&s=0&a=0&seq=50", "l=0&t=-1&s=0&a=0&seq=50",
                       "l=0&t=0&s=101&a=0&seq=50",   "l=0&t=0&s=-101&a=0&seq=50", "l=0&t=0&s=0&a=2&seq=50",
                       "l=0&t=0&s=0&a=0&seq=-1",     "l=0&t=0&s=0&a=0&seq=2147483648"};
  for (const char* q : bad) {
    s.api("/cmd", q);
    EQ(s.code, 400);
    CONTAINS(s.last, "out of range");
  }
  const char* malformed[] = {"t=0&s=0&a=0&seq=50", "l=0&t=1x&s=0&a=0&seq=50", "l=0&t=&s=0&a=0&seq=50", "",
                             "l=0&t=0&s=0&a=0"};
  for (const char* q : malformed) {
    s.api("/cmd", q);
    EQ(s.code, 400);
    CONTAINS(s.last, "bad command");
  }
  EQ(s.c.lastSeq(), 1u);
  // stale: same or lower seq inside a session
  s.api("/cmd", "l=0&t=0&s=0&a=0&seq=10");
  EQ(s.code, 200);
  s.api("/cmd", "l=0&t=0&s=0&a=0&seq=10");
  EQ(s.code, 409);
  CONTAINS(s.last, "stale");
  s.api("/cmd", "l=0&t=0&s=0&a=0&seq=9");
  EQ(s.code, 409);
  s.api("/cmd", "l=0&t=0&s=0&a=1&seq=11");
  EQ(s.c.state(), ST_ARMED);
  // a stale arming command cannot arm
  Sim t;
  t.boot();
  t.api("/cmd", "l=0&t=0&s=0&a=0&seq=20");
  t.api("/cmd", "l=0&t=0&s=0&a=1&seq=19");
  EQ(t.code, 409);
  EQ(t.c.state(), ST_DISARMED);
  // after the link was lost a new session may start with any seq (page reloaded)
  t.run(600);
  t.api("/cmd", "l=0&t=0&s=0&a=0&seq=1");
  EQ(t.code, 200);
  t.api("/cmd", "l=0&t=0&s=0&a=1&seq=2");
  EQ(t.c.state(), ST_ARMED);
  // order of the keys does not matter
  Sim u;
  u.boot();
  u.api("/cmd", "seq=5&a=0&s=0&t=0&l=0");
  EQ(u.code, 200);
  // steering only acts while armed; the thrust slider maps onto the cap
  Sim v;
  v.boot();
  v.cmd(0, 0, -100, 0);
  v.step();
  EQ(v.o.rudderUs, 1500);
  v.arm();
  v.cmd(0, 50, -100, 1);
  v.step();
  EQ(v.o.rudderUs, 1306);
  v.fly(3000, 0, 50, -50);
  EQ(v.o.thrustUs, 1400);
  EQ(v.o.liftUs, 1000);
  EQ(v.o.rudderUs, 1403);
  CONTAINS(v.api("/state", ""), "\"thrust\":40");
  // api paths
  v.api("/nope", "");
  EQ(v.code, 404);
  v.api("/state", "");
  EQ(v.code, 200);
  CONTAINS(v.last, "\"mv\":7403");  // pinFor(7400) = 1837 mV reads 7403 mV
  CONTAINS(v.last, "\"link\":true");
  CONTAINS(v.last, "\"warn\":false");
}

// ---------------------------------------------------------------- console
static void testConsole() {
  Sim s;
  s.boot();
  CONTAINS(s.line("help"), "test esc");
  CONTAINS(s.line("status"), "state DISARMED");
  CONTAINS(s.line("status"), "wifi not set");
  CONTAINS(s.line("bogus"), "ERR unknown");
  CONTAINS(s.line("wifi short"), "ERR password");
  CONTAINS(s.line("wifi has space"), "ERR password");
  EQ(s.c.takeSave(), 0);
  std::string r = s.line("wifi hover-pass-1");
  CONTAINS(r, "OK wifi");
  CHECK(r.find("hover-pass-1") == std::string::npos);
  EQ(s.c.takeSave(), SAVE_WIFI);
  STREQ(s.c.settings().pw, "hover-pass-1");
  CHECK(s.line("status").find("hover-pass-1") == std::string::npos);
  CONTAINS(s.line("wifi off"), "OK wifi off");
  EQ(strlen(s.c.settings().pw), 0u);
  EQ(s.c.takeSave(), SAVE_WIFI);
  // trim
  CONTAINS(s.line("trim 50"), "centre 1550");
  EQ(s.c.takeSave(), SAVE_SETTINGS);
  s.step();
  EQ(s.o.rudderUs, 1550);
  CONTAINS(s.line("trim 101"), "ERR trim");
  CONTAINS(s.line("trim -101"), "ERR trim");
  EQ(s.c.settings().trim, 50);
  s.line("trim 0");
  // rudder direction
  CONTAINS(s.line("rudder reverse"), "OK rudder reverse");
  s.arm();
  s.cmd(0, 0, 100, 1);
  s.step();
  EQ(s.o.rudderUs, 1306);
  s.cmd(0, 0, 0, 0);
  s.line("rudder normal");
  CHECK(!s.c.settings().reverse);
  // status LED pin (board variants)
  CONTAINS(s.line("led 48"), "GPIO48");
  EQ(s.c.settings().ledPin, 48);
  CONTAINS(s.line("led 7"), "ERR unknown");
  s.line("led 38");
  EQ(s.c.settings().ledPin, 38);
  // voltage calibration
  EQ(s.c.pack(), 7403u);
  CONTAINS(s.line("vcal 7600"), "OK cal 1026");
  EQ(s.c.settings().cal, 1026);
  EQ(s.c.pack(), 7595u);
  s.run(200);
  EQ(s.c.pack(), 7595u);  // later samples keep the calibration
  CONTAINS(s.line("vcal 9500"), "ERR vcal");
  CONTAINS(s.line("vcal 4000"), "ERR vcal");
  EQ(s.c.settings().cal, 1026);
  s.pin = pinFor(4030);
  s.run(300);
  CONTAINS(s.line("vcal 8000"), "outside 800..1200");
  EQ(s.c.settings().cal, 1026);
  Sim n(1000, 0);
  n.boot();
  CONTAINS(n.line("vcal 7400"), "ERR no pack");
  // line length
  std::string longLine(LINE_MAX_CHARS + 5, 'x');
  CONTAINS(s.line(longLine.c_str()), "ERR line too long");
  CONTAINS(s.line("help"), "commands");
  // CR+LF and empty lines are ignored
  s.c.feed(s.now, '\r');
  s.c.feed(s.now, '\n');
  CHECK(s.c.reply() == nullptr);
}

// ---------------------------------------------------------------- console tests
static void testServoTest() {
  Sim s;
  s.boot();
  CONTAINS(s.line("test servo"), "OK test servo");
  EQ(s.c.test(), T_SERVO);
  uint32_t t0 = s.now;
  uint16_t mx = 0, mn = 2000;
  while (s.c.test() == T_SERVO && s.now - t0 < 4000) {
    s.step();
    if (s.o.rudderUs > mx) mx = s.o.rudderUs;
    if (s.o.rudderUs < mn) mn = s.o.rudderUs;
    if (s.now - t0 == 500) EQ(s.o.rudderUs, 1597);
    if (s.now - t0 == 1500) EQ(s.o.rudderUs, 1500);
  }
  EQ(mx, 1694);
  EQ(mn, 1306);
  EQ(s.o.rudderUs, 1500);
  CHECK(s.now - t0 >= 3000 && s.now - t0 <= 3010);
  EQ(s.o.liftUs, 1000);
  // any line stops it
  s.line("test servo");
  s.run(500);
  CONTAINS(s.line("status"), "test stopped");
  s.step();
  EQ(s.o.rudderUs, 1500);
  EQ(s.c.test(), T_NONE);
  // refused while armed
  s.arm();
  CONTAINS(s.line("test servo"), "ERR test servo only while DISARMED");
  CONTAINS(s.line("test esc"), "ERR test esc only while DISARMED");
}

static void testEscTest() {
  Sim s;
  s.boot();
  CONTAINS(s.line("test esc"), "noprops");
  EQ(s.c.test(), T_ESC_CONFIRM);
  s.run(500);
  EQ(s.o.liftUs, 1000);  // nothing spins before the answer
  CONTAINS(s.line("yes"), "cancelled");
  EQ(s.c.test(), T_NONE);
  s.line("test esc");
  s.run(TEST_ESC_CONFIRM_MS + 10);
  EQ(s.c.test(), T_NONE);
  STREQ(s.c.event(), "test esc cancelled (no answer)");
  // the real run
  s.line("test esc");
  CONTAINS(s.line("noprops"), "OK test esc");
  uint32_t t0 = s.now;
  uint16_t liftMax = 0, thrustDuringLift = 0, liftDuringThrust = 0, thrustMax = 0;
  while (s.c.test() == T_ESC_RUN && s.now - t0 < 8000) {
    s.step();
    uint32_t e = s.now - t0;
    if (e < 2000) {
      if (s.o.liftUs > liftMax) liftMax = s.o.liftUs;
      if (s.o.thrustUs > thrustDuringLift) thrustDuringLift = s.o.thrustUs;
    } else if (e >= 3000 && e < 5000) {
      if (s.o.thrustUs > thrustMax) thrustMax = s.o.thrustUs;
      if (s.o.liftUs > liftDuringThrust) liftDuringThrust = s.o.liftUs;
    } else if (e < 3000) {
      CHECK(s.o.liftUs == 1000 && s.o.thrustUs == 1000);
    }
    if (e == 200) EQ(s.o.liftUs, 1050);  // soft start applies to the test too
  }
  EQ(liftMax, 1100);
  EQ(thrustDuringLift, 1000);
  EQ(thrustMax, 1100);
  EQ(liftDuringThrust, 1000);
  STREQ(s.c.event(), "test esc done");
  s.step();
  EQ(s.o.liftUs, 1000);
  EQ(s.o.thrustUs, 1000);
  // a page cannot arm during the test; any console line stops the motor
  s.line("test esc");
  s.line("noprops");
  s.cmd(0, 0, 0, 0);
  s.cmd(0, 0, 0, 1);
  EQ(s.c.state(), ST_DISARMED);
  CONTAINS(s.last, "console test running");
  s.run(1000);
  CHECK(s.o.liftUs > 1000);
  CONTAINS(s.line("x"), "test stopped");
  s.step();
  EQ(s.o.liftUs, 1000);
  // battery drop during the run stops it
  s.line("test esc");
  s.line("noprops");
  s.run(500);
  s.pin = pinFor(6000);
  s.run(200);
  EQ(s.c.test(), T_NONE);
  EQ(s.o.liftUs, 1000);
  // and it refuses to start without the pack
  CONTAINS(s.line("test esc"), "needs the pack");
}

// ---------------------------------------------------------------- LED, millis wrap
static void testLed() {
  Sim s;
  CHECK(s.o.r > 0 && s.o.g > 0 && s.o.b == 0);  // boot: yellow
  s.boot();
  CHECK(s.o.r == 0 && s.o.g > 0 && s.o.b == 0);  // disarmed: green
  s.arm();
  s.step();
  CHECK(s.o.r > 0 && s.o.g == 0 && s.o.b == 0);  // armed: red
  s.cmd(0, 0, 0, 0);
  s.line("test servo");
  s.step();
  CHECK(s.o.r == 0 && s.o.g == 0 && s.o.b > 0);  // test: blue
  EQ(s.o.b, LED_LEVEL);
}

static void testWrap() {
  Sim s(0xFFFFFFFFu - 2000u);
  s.run(2900);  // the boot hold runs across the millis() wrap
  EQ(s.c.state(), ST_BOOT);
  EQ(s.o.liftUs, 1000);
  CHECK(s.c.battValid());  // battery sampling keeps going across the wrap
  s.run(100);
  EQ(s.c.state(), ST_DISARMED);
  CHECK(s.now < 2000u);  // millis wrapped during the boot hold
  s.arm();
  EQ(s.c.state(), ST_ARMED);
  Sim t(0xFFFFFFFFu - 3300u);
  t.boot();
  t.arm();
  t.fly(200, 1, 0, 0);
  t.cmd(1, 0, 0, 1);
  uint32_t t0 = t.now;  // just before the wrap
  t.run(500);
  EQ(t.c.state(), ST_ARMED);
  t.run(20);
  EQ(t.c.state(), ST_DISARMED);
  CHECK(t.now < t0);
}

int main() {
  testHelpers();
  testSafeBoot();
  testBoot();
  testSettings();
  testArming();
  testLinkLoss();
  testRamp();
  testLowBattery();
  testCommands();
  testConsole();
  testServoTest();
  testEscTest();
  testLed();
  testWrap();
#ifdef HOV_FORCE_RTL
  printf("forced right-to-left order: ");
#endif
  printf("%d checks, %d failed\n", checks, fails);
  return fails ? 1 : 0;
}
