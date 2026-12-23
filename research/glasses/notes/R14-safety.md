# R14 Safety and law: camera glasses, Canada/Ontario (23 Dec 2026). Not legal advice.

## Recommendation
Build it, with these five decisions:
1. **Protected pouch cell** (own protection board), behind the ear, fixed, with room to swell; charger with temperature sensing.
2. **43 °C is the skin-surface ceiling.** Heat, not weight, may limit recording time. Add a thermal cut-off.
3. **Certified Bluetooth module at low power. No Wi-Fi transmitting while the glasses are worn.**
4. **White recording LED that the camera physically depends on**, plus a light sensor to catch a covered LED.
5. **Recording only by a deliberate button press; it stops when a temple is folded and after 10 minutes unless renewed.** This limits the chance of recording conversations the wearer is not part of.

## Design requirements (25)
Type: **L** = law, **S** = standard or regulator's technical limit (voluntary for a private one-off unless noted), **G** = good practice. Figures marked "mine" are engineering choices, not from the source.

| # | Type | Requirement | Test | Source |
|---|---|---|---|---|
|1|S|Cell is a named-maker Li-ion polymer with IEC 62133-2 certificate and UN 38.3 test report. No salvaged or anonymous cells.|Documents on file before order.|[IEC 62133-2 scope](https://standards.iteh.ai/catalog/standards/iec/b2bb0fcc-56f5-462f-8637-68a21a1139e6/iec-62133-2-2017) (excerpt); [TC](https://tc.canada.ca/en/dangerous-goods/shipping-importing-devices-containing-lithium-batteries) (excerpt); example [Honcell](https://www.honcell.com/Public/Uploads/uploadfile/files/20240628/DATASHEETHCP104060NZC3.7V3000mAhPACK2024.pdf)|
|2|S|Protection circuit at the cell: overcharge (trip ≤4.25 V), over-discharge (≥2.5 V), over-current, short circuit. Independent of the charger.|Read pack datasheet; short the output through a test fuse and confirm trip and recovery.|[Honcell §15.6](https://www.honcell.com/Public/Uploads/uploadfile/files/20240628/DATASHEETHCP104060NZC3.7V3000mAhPACK2024.pdf)|
|3|S|Charger: CC/CV, 4.20 V, current ≤ cell rating, NTC at the cell, charging only 0–45 °C (or the cell sheet's tighter range).|Substitute NTC resistance for −5 and 50 °C: charge current 0.|Same sheet (0–45 °C, 4.20 V); [IEC 62133-2 Annex A](https://cdn.standards.iteh.ai/samples/21479/64165776fdae47ef8668043df988b073/IEC-62133-2-2017.pdf) (excerpt)|
|4|G|Cell glued or taped by its largest face; no movement; no screw, pin, solder spike or sharp edge facing it; insulation between wires and cell. Screws cannot reach the cell even if over-long.|CAD section review; shake: no rattle.|Honcell §15.6–15.9|
|5|G|Free space over the cell face ≥10 % of thickness, minimum 0.5 mm (mine). No rigid part presses on it; pouch seals and tabs not bent.|CAD measurement.|[GEB 8–10 % allowance](https://www.geblipo.com/product/geb-352030-3-7v-150mah-lipo-battery-cell/) (search excerpt); Honcell §15.10|
|6|G|No cell crosses or touches a hinge. Wires through a hinge: strain relief, and fed from the protected (or fused) side so a pinched wire trips rather than heats.|5,000 open/close cycles (mine), then continuity; short at hinge trips protection.|Honcell §15.8.1; cycle count mine|
|7|G|Sweat and rain resistant: cell and board never wetted; coated board; sealed seams; no opening under the brow.|Light spray 5 min, then dry and check; no water at cell indicator paper.|Honcell §15.8.4|
|8|G|Service rules printed for owner: after a hard drop or crush, stop, open and inspect; retire cell if dented, swollen, smelling or hot; never charge it; do not charge on the head, on a bed or unattended. Cell reachable by the builder.|Card exists; cell replaceable without cutting it free with a blade.|Honcell §15.8–15.10; [Health Canada](https://www.canada.ca/en/health-canada/services/household-products/battery-safety/lithium-ion.html) (excerpt); [LG](https://lgensol.com/safe) (excerpt)|
|9|L (shipping) / G|Travel in cabin baggage, never checked; never fly or ship a damaged cell. Storage half charged, cool.|Card.|[Transport Canada](https://tc.canada.ca/en/dangerous-goods/transporting-batteries), [CATSA](https://catsa-acsta.gc.ca/en/guidelines-batteries) (excerpts)|
|10|S|Every skin-contact surface ≤43 °C at 25 °C ambient in worst case (record + Bluetooth music, steady state; and charging). Other touchable surfaces ≤48 °C.|Thermocouples taped on, 40 min run.|IEC 62368-1 Table 38 as summarised: [Electronics Cooling](https://www.electronics-cooling.com/2025/07/thermal-design-for-externally-worn-wearable-electronics/) (>8 h worn: 43–48 °C; >1 min: 48 °C). I take the low end.|
|11|G|Firmware/hardware thermal cut-off: stop recording with a tone when the inner surface would reach 43 °C (calibrate against board NTC); cell >60 °C disconnects load.|Warm with hair dryer; confirm stop.|Threshold from #10; [cell 60 °C discharge limit](https://www.honcell.com/Public/Uploads/uploadfile/files/20240628/DATASHEETHCP104060NZC3.7V3000mAhPACK2024.pdf)|
|12|S|Music at maximum volume ≤85 dB(A) at the wearer's ear position; volume after power-on no more than mid-scale.|Pink noise, sound meter or phone app at ear position, limit 82 dBA reading to cover meter error (mine).|[IEC 62368-1 85 dBA level](https://itu.int/en/ITU-T/studygroups/2022-2024/16/Documents/ws/20230609-P02.pdf) (excerpt; EN version uses 80); [Health Canada](https://www.canada.ca/en/health-canada/services/noise-your-health/protect-hearing-health.html) (excerpt)|
|13|G (FDA rule is US law)|Lenses are bought, not printed: impact-resistant (21 CFR 801.410), UV400 / ISO 12312-1 if tinted. Card: these are not safety glasses.|Supplier statement.|[FDA](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/guidance-document-nonprescription-sunglasses-guidance-industry) (excerpt); [Meta warnings](https://www.meta.com/legal/ai-glasses/health-and-safety-warnings/meta-ray-ban-display/) (excerpt)|
|14|G|Front frame and hinge area in tough plastic (PA or PETG, not PLA); camera window and lenses captive from inside; no loose metal or glass toward the eye.|Three 1 m drops on concrete with dummy cell: nothing breaks off near eyes, cell stays seated.|Drop height from Honcell cell test; material choice mine|
|15|G|No printed or carbon-filled surface relied on as skin-safe. Nose pads are bought silicone; ear ends sleeved; no bare CF filament on skin; metal on skin is titanium or nickel-free (EU benchmark 0.5 µg/cm²/week).|BOM check; 48 h wear with no redness.|[EN 16128](https://www.sgs.com/en-sk/news/2025/12/safeguards-18125-cen-issues-en-16128-2025-nickel-release-standard); [no biocompatibility testing, Polymaker](https://wiki.polymaker.com/polymaker-products/about-polymaker/unique-product-questions) (excerpts)|
|16|L|Radio is a module with ISED modular certification, integrated exactly per its instructions (antenna, power). Never sell, lease or offer these glasses.|IC number found in ISED's Radio Equipment List; label or card "Contains IC: …".|[RSS-Gen](https://ised-isde.canada.ca/site/spectrum-management-telecommunications/en/devices-and-equipment/radio-equipment-standards/radio-standards-specifications-rss/rss-gen-general-requirements-compliance-radio-apparatus) §3.9, §9; [ISED Q&A](https://ised-isde.canada.ca/site/certification-engineering-bureau/en/common-questions-and-answers)|
|17|S|Transmit power including tolerance ≤3 mW (+4 dBm) if antenna is ≤5 mm from skin; ≤7 mW if ≥10 mm. Head limit 1.6 W/kg.|Firmware power setting; CAD antenna-to-skin distance.|[RSS-102 Issue 6, Table 11](https://ised-isde.canada.ca/site/spectrum-management-telecommunications/en/node/280)|
|18|G|No Wi-Fi/other radio transmitting while worn. Videos move by USB. If Wi-Fi is ever added, firmware allows it only with temples folded.|Spectrum/phone scan while worn shows only Bluetooth.|Follows from #17 (typical Wi-Fi 30–100 mW, memory)|
|19|G (brief)|White LED, steady whenever the camera is powered. Front face, outer corner, forward-facing, ≥2 mm aperture, visible ±50°. Target 300–700 mcd on axis (mine). Must not shine into wearer's eye; LED in IEC 62471 exempt group.|Seen at 3 m outdoors in daylight by a person not told where to look; invisible to wearer in a dark room; datasheet.|[Meta: 2 mm](https://about.fb.com/wp-content/uploads/2026/07/Bystander-Privacy.pdf); [Hamburg: hard to see in sun](https://www.notebookcheck.net/Meta-fixed-the-capture-LED-but-it-still-failed-testing-in-Hamburg.1405004.0.html) (excerpt)|
|20|G (brief)|Hard-wired interlock: camera sensor held unpowered/in reset unless current actually flows through the LED (series sense resistor and transistor). No software pin can separate them.|Lift LED leg: no video. Short LED: no video (design comparator for both). Code cannot drive LED off while sensor runs.|Brief; design mine|
|21|G|Covered-LED detection: light sensor in the LED window; if it reads dark while the camera sees a bright scene, or reflected LED light jumps, stop recording and beep. Check continuously, not only at start.|Tape over LED before and during recording: stops within 5 s.|Meta's [one-time check was bypassed](https://9to5google.com/2026/08/28/meta-ray-ban-smart-glasses-privacy-led-loophole-update/) (excerpt) and was changed to [continuous](https://about.fb.com/wp-content/uploads/2026/07/Bystander-Privacy.pdf)|
|22|L (purpose) / G (mechanism)|Camera and microphone capture only after a physical button press on the glasses. No remote start, no pre-roll buffer, no always-listening. Start and stop tones.|Code and behaviour review.|[Criminal Code s.184](https://laws-lois.justice.gc.ca/eng/acts/c-46/section-184.html) (excerpt)|
|23|G|Recording stops when either temple is folded (hinge switch or Hall sensor), after 10 min unless the button is pressed again, and on USB power. Files are finalised safely.|Fold, wait, plug in.|Same, mine|
|24|G|Removable or easily visible camera identity: do not disguise LED or lens; owner card gives an audio-and-video-off way (power switch).|Inspection.|[Hamburg calls such glasses disguised cameras](https://petapixel.com/2026/08/04/meta-smart-glasses-face-calls-for-bans-across-europe-over-privacy-concerns/) (excerpt)|
|25|L + G|Owner card with the use rules below.|Card printed and read.|below|

## Owner's rules (for #25)
- **Sound (law):** recording a private conversation is lawful with consent of one party, such as you as a participant (s.184(2)(a)). Recording one you are not part of, for example leaving the glasses recording and walking away, can be an offence, up to 5 years. [s.184](https://laws-lois.justice.gc.ca/eng/acts/c-46/section-184.html) (excerpt).
- **Video (law):** secret recording where there is a reasonable expectation of privacy (washrooms, change rooms, bedrooms, nudity, sexual purpose) is voyeurism; sharing it is a further offence. [s.162](https://laws-lois.justice.gc.ca/eng/acts/C-46/section-162.html); the test looks at context, not only place ([R v Jarvis, 2019 SCC 10](https://www.canlii.org/en/ca/scc/doc/2019/2019scc10/2019scc10.html)) (excerpts). Rule: glasses off in washrooms, locker rooms, medical rooms.
- **Courts (law, Ontario):** no recording of proceedings, or of people coming and going in the courthouse, without permission (Courts of Justice Act s.136). [Ontario Court of Justice](https://www.ontariocourts.ca/ocj/public-access/court-proceedings/) (excerpt). Power off.
- **Privacy law:** PIPEDA does not cover purely personal or domestic use ([OPC](https://www.priv.gc.ca/en/privacy-topics/information-and-advice-for-individuals/your-privacy-rights/businesses-and-your-personal-information/), excerpt). That is not a general permission: civil claims (intrusion upon seclusion, Jones v Tsige, memory), and filming for a business changes this.
- **Private places (gyms, shops, workplaces):** the owner or employer may forbid it; ask (memory).
- **Borders:** power off in customs areas (memory; I found no source).
- **Driving:** no Ontario rule on camera glasses found. Using a smartwatch has been convicted as distracted driving ([R v Ambrose](https://www.dww.com/articles/ontario-driver-convicted-of-distracted-driving-for-using-smartwatch), excerpt). Do not press buttons while driving; if the wide temples hide your shoulder check, do not wear them. HTA s.74 (view obstruction) exists; wording not checked.

## Options compared
| Choice | Chosen | Rejected, and why |
|---|---|---|
|Skin temperature|43 °C|48 °C: allowed for under 8 h per the same table summary; thinner margin with a cell next to the head|
|Radio|certified module ≤+4 dBm|own radio chip and antenna: the research exemption (RSS-Gen §3.9) covers R&D, experiments and demos, may need a developmental licence, and I found no "home-built for personal daily use" exemption|
|LED interlock|series current sense|GPIO-driven LED: software can lie; LED merely on the camera rail: open LED still records|
|Covered LED|light sensor + firmware|nothing: known bypass; camera-only detection cannot see its own LED (mine)|

## Numbers for the team
- Surface ≤43 °C skin, ≤48 °C other. Rough heat budget (mine, natural convection ~10 W/m²K, memory; ~54 cm² per temple): about **1 W per temple at 25 °C room, about 0.4 W at 35 °C**, only if spread evenly. A camera chip of 0.5–1 W (memory) needs a metal or graphite spreader on the **outer** face and a gap on the skin side.
- Charge 4.20 V, 0–45 °C; discharge −20–60 °C; storage about 50 %.
- Cell pocket: thickness + ≥10 % (≥0.5 mm).
- Sound ≤85 dB(A) at ear.
- RF ≤3 mW at ≤5 mm, ≤7 mW at 10 mm (2450 MHz).
- LED 2 mm, white, 300–700 mcd, a few mA; check forward voltage headroom at 3.0 V battery (likely needs a boosted or 5 V feed, memory).
- Extra parts: NTC, hinge Hall sensor + magnet, ambient light sensor, sense transistor/comparator, power switch.

## Risks and what would change my mind
- **Biggest: heat.** A thermal mock-up (resistor at expected watts in a printed temple) should precede the final board. If it fails, shorten clips or move the chip to the other temple from the cell.
- Pouch cell beside the head in a hand-printed shell has no drop or crush qualification. The finished product is not IEC 62368-1 tested.
- A module certification with a stated minimum separation larger than a temple allows would force another module.
- 85 dB(A) from small open speakers is probably easy; if music is too quiet outdoors, I would not raise the limit.
- A bright LED annoys at night. Dimming by ambient light is acceptable if it stays clearly visible; it must never go off.
- A light does not equal consent: regulators in Europe say so. Tell people.

## Not verified
- Normative texts of IEC 62368-1, 62133-2, 62471, ISO 13732-1, IEC 60601-1 (paid). Temperature and sound figures come from secondary summaries.
- Justice Laws refused my page reader (HTTP 403): s.184, s.162, PIPEDA wording rests on search excerpts. PIPEDA subsection number is inconsistent between sources.
- Whether ICES-003 (digital apparatus) matters for a non-sold one-off.
- Canadian rules for non-prescription sunglasses or nickel: none found (not proof none exist).
- CBSA photography rules; HTA s.74 wording; OPC has no smart-glasses guidance that I found.
- Items marked "(excerpt)" were read only as search-result text, not the opened page.
