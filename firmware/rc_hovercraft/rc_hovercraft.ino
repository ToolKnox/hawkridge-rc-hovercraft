// RC hovercraft firmware - ESP32-S3-DevKitC-1 (FQBN esp32:esp32:esp32s3:CDCOnBoot=cdc), docs/firmware-spec.md.
// Copyright (c) 2026 Hawkridge. MIT licence, see firmware/LICENSE.
//
// This file only maps pins, LEDC (three 50 Hz servo pulses), the ADC, the on-board RGB LED, Wi-Fi, the web server
// and Preferences. Every decision is made in hover_logic.h (host-tested). Core 1 (loop): 10 ms control step + USB
// console. Core 0 (web task): access point + phone page.
#include <Arduino.h>
#include <Preferences.h>
#include <WebServer.h>
#include <WiFi.h>
#include <esp_task_wdt.h>

#include "config.h"
#include "hover_logic.h"
#include "pins.h"
#include "web_page.h"

static hov::Craft craft;
static SemaphoreHandle_t lock;
static Preferences prefs;
static WebServer server(80);
static volatile bool apRestart = false;
static volatile bool apAllowed = false;
static uint32_t nextUs;
static const char* NVS_NS = "hover";

struct Hal {
  void outLow(int p) {
    pinMode(p, OUTPUT);
    digitalWrite(p, LOW);
  }
  void attach(int p) { ledcAttach(p, hov::PWM_HZ, hov::PWM_BITS); }  // starts at duty 0: pin stays LOW
  void write(int p, uint32_t duty) { ledcWrite(p, duty); }
};

static void loadSettings(hov::Settings& s) {
  prefs.begin(NVS_NS, true);
  s.trim = prefs.getShort("trim", 0);
  s.cal = prefs.getUShort("cal", 1000);
  s.reverse = prefs.getBool("rev", false);
  s.ledPin = prefs.getUChar("led", hov::LED_PIN_DEF);
  String pw = prefs.getString("wifipw", "");
  snprintf(s.pw, sizeof(s.pw), "%s", pw.c_str());
  prefs.end();
}

static void saveSettings(uint8_t bits, const hov::Settings& s) {
  prefs.begin(NVS_NS, false);
  if (bits & hov::SAVE_SETTINGS) {
    prefs.putShort("trim", s.trim);
    prefs.putUShort("cal", s.cal);
    prefs.putBool("rev", s.reverse);
    prefs.putUChar("led", s.ledPin);
  }
  if (bits & hov::SAVE_WIFI) prefs.putString("wifipw", s.pw);
  prefs.end();
}

// ---- web (core 0)
static void apiRoute() {
  static char reply[260];
  String q;
  for (int i = 0; i < server.args(); i++) {
    if (server.argName(i) == "plain") continue;
    if (q.length()) q += '&';
    q += server.argName(i);
    q += '=';
    q += server.arg(i);  // command values are plain numbers; anything else is rejected by the parser
  }
  String path = server.uri();
  xSemaphoreTake(lock, portMAX_DELAY);
  const char* j = craft.api(millis(), path.c_str(), q.c_str());
  int code = craft.apiCode();
  strncpy(reply, j, sizeof(reply) - 1);
  reply[sizeof(reply) - 1] = 0;
  xSemaphoreGive(lock);
  server.sendHeader("Cache-Control", "no-store");
  server.send(code, "application/json", reply);
}

static void restartAp(bool& apOn) {
  char pass[hov::PW_MAX + 1];
  xSemaphoreTake(lock, portMAX_DELAY);
  snprintf(pass, sizeof(pass), "%s", craft.settings().pw);
  xSemaphoreGive(lock);
  if (apOn) {
    server.stop();
    WiFi.softAPdisconnect(true);
    WiFi.mode(WIFI_OFF);
    apOn = false;
  }
  if (pass[0]) {  // no default password: the access point runs only after "wifi <password>" on the console
    uint64_t mac = ESP.getEfuseMac();
    char ssid[16];
    snprintf(ssid, sizeof(ssid), "hover-%02X%02X", (unsigned)((mac >> 32) & 0xff), (unsigned)((mac >> 40) & 0xff));
    WiFi.mode(WIFI_AP);
    if (WiFi.softAP(ssid, pass)) {
      server.begin();
      apOn = true;
      Serial.printf("wifi access point %s, page http://192.168.4.1/\n", ssid);  // never the password
    }
  } else {
    Serial.println("wifi off (set a password with: wifi <password>)");
  }
  memset(pass, 0, sizeof(pass));
}

static void webTask(void*) {
  bool apOn = false;
  server.on("/", HTTP_GET, [] {
    server.sendHeader("Cache-Control", "no-store");
    server.send(200, "text/html", WEB_PAGE);
  });
  server.on("/cmd", HTTP_GET, apiRoute);
  server.on("/state", HTTP_GET, apiRoute);
  server.onNotFound([] { server.send(404, "text/plain", "not found"); });
  while (!apAllowed) vTaskDelay(pdMS_TO_TICKS(20));  // Wi-Fi only after the 3 s boot hold
  apRestart = true;
  for (;;) {
    if (apRestart) {
      apRestart = false;
      restartAp(apOn);
    }
    if (apOn) server.handleClient();
    vTaskDelay(pdMS_TO_TICKS(2));
  }
}

// ---- setup / loop (core 1)
static uint16_t lastLift, lastThrust, lastRudder;
static uint8_t ledPin, ledR = 255, ledG = 255, ledB = 255;

void setup() {
  hov::Settings s;
  loadSettings(s);  // only reads NVS: no pulse yet
  // Safe state first (spec "States" 1): pins LOW, attach, 1000 us on both ESCs, the trimmed centre on the rudder.
  Hal hal;
  hov::safeBoot(hal, hov::rudderUs(0, s.trim, s.reverse));
  lastLift = lastThrust = hov::ESC_MIN_US;
  lastRudder = hov::rudderUs(0, s.trim, s.reverse);

  Serial.begin(115200);
  Serial.setTxTimeoutMs(0);  // never wait for a USB host that is not there
  analogReadResolution(12);
  analogSetPinAttenuation(PIN_VBAT_SENSE, ADC_11db);

  lock = xSemaphoreCreateMutex();
  craft.begin(millis(), s);
  ledPin = craft.settings().ledPin;
  memset(s.pw, 0, sizeof(s.pw));
  Serial.println("RC hovercraft " FW_VERSION " - ESCs held at 1000 us for 3 s; type help");

  xTaskCreatePinnedToCore(webTask, "web", 6144, nullptr, 1, nullptr, 0);

  // Task watchdog on the loop task: 2 s, panic = reset (the pins go LOW at reset, then the safe boot runs again).
  esp_task_wdt_config_t wdt = {.timeout_ms = 2000, .idle_core_mask = 0, .trigger_panic = true};
  if (esp_task_wdt_reconfigure(&wdt) != ESP_OK) esp_task_wdt_init(&wdt);
  esp_task_wdt_add(nullptr);
  nextUs = micros();
}

void loop() {
  uint32_t us = micros();
  if ((int32_t)(us - nextUs) < 0) return;
  nextUs += hov::TICK_MS * 1000u;
  if ((uint32_t)(us - nextUs) > 50000u) nextUs = us + hov::TICK_MS * 1000u;  // resync after a long stall

  uint16_t pinMv = (uint16_t)analogReadMilliVolts(PIN_VBAT_SENSE);
  static char reply[320], event[96];
  static hov::Settings snap;
  reply[0] = event[0] = 0;

  xSemaphoreTake(lock, portMAX_DELAY);
  uint32_t now = millis();
  hov::Outputs o = craft.tick(now, pinMv);
  while (Serial.available() > 0) {
    craft.feed(now, (char)Serial.read());
    if (craft.reply()) {  // one reply per line; print it before the next line is parsed
      strncpy(reply, craft.reply(), sizeof(reply) - 1);
      craft.clearReply();
      xSemaphoreGive(lock);
      Serial.println(reply);
      reply[0] = 0;
      xSemaphoreTake(lock, portMAX_DELAY);
    }
  }
  if (craft.event()) {
    strncpy(event, craft.event(), sizeof(event) - 1);
    craft.clearEvent();
  }
  uint8_t bits = craft.takeSave();
  if (bits) snap = craft.settings();
  uint8_t wantLed = craft.settings().ledPin;
  xSemaphoreGive(lock);

  if (o.liftUs != lastLift) ledcWrite(PIN_ESC_LIFT, hov::dutyFromUs(lastLift = o.liftUs));
  if (o.thrustUs != lastThrust) ledcWrite(PIN_ESC_THRUST, hov::dutyFromUs(lastThrust = o.thrustUs));
  if (o.rudderUs != lastRudder) ledcWrite(PIN_RUDDER, hov::dutyFromUs(lastRudder = o.rudderUs));
  if (wantLed != ledPin) {  // `led 38|48` (board variants move the RGB LED)
    rgbLedWrite(ledPin, 0, 0, 0);
    ledPin = wantLed;
    ledR = ledG = ledB = 255;
  }
  if (o.r != ledR || o.g != ledG || o.b != ledB) {
    ledR = o.r;
    ledG = o.g;
    ledB = o.b;
    rgbLedWrite(ledPin, ledR, ledG, ledB);
  }
  if (o.apAllowed) apAllowed = true;
  if (event[0]) Serial.println(event);
  if (bits) {
    saveSettings(bits, snap);
    if (bits & hov::SAVE_WIFI) apRestart = true;
    memset(snap.pw, 0, sizeof(snap.pw));
  }
  esp_task_wdt_reset();
}
