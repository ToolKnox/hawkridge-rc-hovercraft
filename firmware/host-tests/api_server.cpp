// Host build of the hovercraft's web API for trying the page in a desktop browser (no board).
// Copyright (c) 2026 Hawkridge. MIT licence, see firmware/LICENSE.
//
// Reads requests on stdin, one per line: "<path>\t<query>", and answers each with one line "<http code>\t<json>".
// Between requests the 10 ms step runs on the wall clock, so the boot hold, soft start, link timeout and landing
// behave as on the board. Extra paths for tests: "/host/pack" with "mv=<pack mV>" sets the simulated pack (default
// 7400); "/host/out" returns the three pulse widths. Started by serve_page.py; see firmware/README.md.
#include <stdio.h>
#include <string.h>
#include <sys/select.h>
#include <time.h>
#include <unistd.h>

#include <string>

#include "hover_logic.h"

static uint64_t wallMs() {
  timespec ts;
  clock_gettime(CLOCK_MONOTONIC, &ts);
  return (uint64_t)ts.tv_sec * 1000u + (uint64_t)ts.tv_nsec / 1000000u;
}

int main() {
  hov::Craft craft;
  hov::Settings st;
  uint32_t packMv = 7400;
  uint32_t now = 1000;
  craft.begin(now, st);
  hov::Outputs o = craft.tick(now, 0);
  uint64_t wall = wallMs(), simMs = 0;
  std::string buf;
  for (;;) {
    uint64_t w = wallMs();
    simMs += w - wall;
    wall = w;
    while (simMs >= hov::TICK_MS) {
      simMs -= hov::TICK_MS;
      now += hov::TICK_MS;
      uint16_t pin = (uint16_t)((packMv * hov::DIV_BOT_OHM + hov::DIV_TOP_OHM + hov::DIV_BOT_OHM - 1) /
                                (hov::DIV_TOP_OHM + hov::DIV_BOT_OHM));
      o = craft.tick(now, pin);
      if (craft.event()) {
        fprintf(stderr, "event %s\n", craft.event());
        craft.clearEvent();
      }
    }
    fd_set fds;
    FD_ZERO(&fds);
    FD_SET(0, &fds);
    timeval tv = {0, 1000};
    if (select(1, &fds, nullptr, nullptr, &tv) <= 0) continue;
    char c[512];
    ssize_t n = read(0, c, sizeof(c));
    if (n <= 0) return 0;
    buf.append(c, (size_t)n);
    size_t nl;
    while ((nl = buf.find('\n')) != std::string::npos) {
      std::string line = buf.substr(0, nl);
      buf.erase(0, nl + 1);
      size_t a = line.find('\t');
      std::string path = line.substr(0, a), query = a == std::string::npos ? "" : line.substr(a + 1);
      char v[16];
      int64_t x;
      if (path == "/host/pack") {
        if (hov::queryArg(query.c_str(), "mv", v, sizeof(v)) && hov::parseInt(v, x) && x >= 0 && x <= 9000)
          packMv = (uint32_t)x;
        printf("200\t{\"reply\":\"OK\"}\n");
      } else if (path == "/host/out") {
        printf("200\t{\"lift\":%u,\"thrust\":%u,\"rudder\":%u}\n", (unsigned)o.liftUs, (unsigned)o.thrustUs,
               (unsigned)o.rudderUs);
      } else {
        const char* j = craft.api(now, path.c_str(), query.c_str());
        printf("%d\t%s\n", craft.apiCode(), j);
      }
      fflush(stdout);
    }
  }
}
