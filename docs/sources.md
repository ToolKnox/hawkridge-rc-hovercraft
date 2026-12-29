# Sources for bought-part dimensions and rules

Saved copies: Hawkridge keeps the fetched files with SHA-256 sums (fetched
2026-12-28; files marked O9 are byte-identical copies from an earlier Hawkridge design). Only bought
parts and rules come from these; every printed part, the firmware spec and the wiring are our own. The comparable
builds by others were read for what the machine does only (originals rule 1).

| Id | What we use | Source (page) | File, sha256 (first 12) |
|---|---|---|---|
| S1 | EMAX MT2204 2300KV drawing: bell 27.9, 29.7 base to bell top, 32.2 overall, M5 prop shaft 12 above the bell, 8 mm boss below, 4 x M3 on a 16 / 19 mm cross; 25 g; thrust table rows 8 V 6x3: 6.4 A 240 g 51.2 W; 12 V 5x3: 7.5 A 310 g 90 W; 12 V 6x3: 11.5 A 440 g 138 W | EMAX USA product page, specification images, https://shop.emax-usa.com/products/emx-mt-1576-emax-mt2204-2300kv-multirotor-motor-cooling-series (images https://cdn.shopify.com/s/files/1/0371/2814/2907/files/MT2204-specification-1.jpg and -2.jpg) | MT2204-specification-2.jpg, 3c06e4989136 ; MT2204-specification-1.jpg, 3968f8b8ad35 |
| S1a | Same EMAX test report as a table image (cross-check of S1) | https://oscarliang.com/emax-mt2204-mt1806-motor-quadcopter-1804/ (image MT2204-test-report.jpg) | MT2204-test-report.jpg, 2f8c1e6ff4dd |
| S3 | 5045 three-blade prop: 5 in, 4.5 in pitch, 5 mm hub hole, hub 9.5 mm thick, 4.5 g | EMAX shop, https://shop.emaxmodel.com/products/2-pairs-5045-3-blade-propeller-abs-cw-ccw-for-mini-quadcopter (page text, read 2026-12-28) | not saved (page text quoted) |
| S10 | ISO 273 clearance hole M3 3.4 (medium) (O9 copy) | https://kernelcad.com/blog/metric-clearance-holes/ | iso273-kernelcad.html, 42f10bec1159 |
| S11 | M3 heat-set insert pilot hole 4.0 mm (O9 copy) | https://www.cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong | cnckitchen-insert-holes.html, 0562c87968f9 |
| S17 | ESP32-S3-DevKitC-1 v1.1 PCB 62.74 x 25.40, header rows 1.27 in from the edges; J1/J3 pin table (J1-4..6 = GPIO4..6, J1-21 5V, J1-22 G, J3-1/21/22 G, J3-4 GPIO1); RGB LED GPIO38 on v1.1 (GPIO48 on v1.0); Espressif's own board has Micro-B ports, many sold boards USB-C: the plug check uses the larger USB-C body (O9 copies) | https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html ; https://dl.espressif.com/dl/schematics/esp_idf/DXF_ESP32-S3-DevKitC-1_V1.1_20220429.pdf | esp32-s3-devkitc-1-user-guide-v1.1.html, 6f286cda1e32 ; esp32-s3-devkitc-1-v1.1-dims.pdf, 9d092400db6f |
| S17b | ESP32-S3: strapping pins GPIO0/3/45/46; ADC1 on GPIO1-10 (O9 copy) | https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf | esp32-s3-datasheet.pdf, 2d5a7cb7fd55 |
| S27 | MG90S: 13.4 g, 22.8 x 12.4, C 28.4, A 32.5, E 32.1, F 18.5 (O9 copy) | https://towerpro.com.tw/product/mg90s | mg90s-towerpro.html, dfc5cac65522 |
| S27a | MG90S drawing: 22.5 x 12, ears 32.5 over, ear level 21, 35.5 to the horn top; 1.5 ms middle, about 1 / 2 ms = -90 / +90 | https://www.electronicoscaldas.com/datasheet/MG90S_Tower-Pro.pdf (p. 1-2) | MG90S_Tower-Pro.pdf, f9ab7305ef54 |
| S27b | MG90S shaft centre 5.8 from the case end (O9 copy) | https://kernelcad.com/standards/mini-servo/mg90s-servo | mg90s-kernelcad.html, 8fd5fcb35c9c |
| S28 | ISO 4762 M3: dk 5.5, k 3.0, key 2.5 (O9 copy); ISO 7380 M3 button head dk 5.7, k 1.65, key 2.0 (S28a, same chart family) | https://baouch.fr/telechargements/en/socket-head-cap-screw-dimensions-chart.pdf | iso4762-baouch.pdf, 4394e118efde |
| S32 | ISO 4032 M3 nut 5.5 AF, 2.4 high (O9 copy) | ISO 4032 sample | iso4032-1999-sample.pdf, 71a1fa370935 |
| S40 | Availability on both shops 2026-12-28 (nothing minted): motor, ESC, 2S LiPo XT60, 2S 20 A BMS, blade fuse holder (scout); 5045 tri-blade prop on AliExpress (3256804323092442, 3256806660176690) and amazon.com (B08VG4JHTJ class), MG90S on both | Hawkridge availability check on both shops, 2026-12-28 | kept by Hawkridge |

Assumed, not from a maker drawing (marked ASSUMED in `cad/params.py`, listed in `docs/risks.md`): pack envelope
35 x 72 x 18 mm and 80 g; ESC envelope 45 x 24 x 8 mm and 26 g;
BMS 45 x 22 x 4; buck 22 x 17 x 4; fuse holder 40 x 15 x 12; prop nut 10 x 5; MG90S case top,
ear holes 27.5 apart, single-arm horn shape; ESP32 module and USB receptacle envelopes; wiring 25 g,
skirt fabric and tape 12 g; inflated skirt depth 22 mm and bulge 5 mm.

Panel-mount parts: none. Power is switched by plugging the pack's XT60 into the BMS pigtail inside the hull; the
ESP32's USB port is reached in place (port check in `cad/checks/geometry_check.py`). No DC jack, switch or button
cut-out is drawn.
