# Milestone 2: do the images change when the records say a road was surfaced?

Begusarai district, Bihar. OMMAS layer report for every month January 2017 - December 2025; Sentinel-2 dry-season (Feb-Apr) and post-monsoon (late Oct-Dec) medians 2017-2025.

## The test, measure by measure

A road counts as "darker" when its road-minus-sides value fell by at least 2 times its usual year-to-year spread. If the images could confirm surfacing, roads would look darker at the recorded date far more often than at made-up dates.

| measure | roads tested | darker at the recorded date | darker at made-up dates (same roads) | darker at made-up dates (roads with no recorded work) |
|---|---|---|---|---|
| soil index | 32 | 16% | 7% | 10% |
| swir16 | 32 | 6% | 10% | 3% |
| swir22 | 32 | 12% | 11% | 4% |
| red | 32 | 9% | 9% | 4% |
| brightness | 32 | 16% | 11% | 8% |

![event study](m2_event_study.png)

![cross-road profile](m2_cross_profile.png)

## Road by road (bare-soil index)

`z` is the change after vs before the recorded work, in units of that road's usual spread (negative = less bare soil, as expected after surfacing).

| block | road | km | work recorded | layer used | z | reading |
|---|---|---|---|---|---|---|
| Bacchwara | BACHWARAPANCHAYAT - GOVINDPUR | 8.65 | - | - | - | no recorded work in 2017-2025 |
| Bacchwara | L039-T01 To Dargahpur (VR39) | 1.23 | 2020-08 to 2020-08 | surface | -2.5 | work recorded; images changed the expected way at that time |
| Bacchwara | T-04 - CHAMATA KURMITOLA | 1.642 | 2018-02 to 2018-03 | surface | -1.0 | work recorded; no clear change in the images |
| Bacchwara | X Road - Chan Barkhut C. Ghat | 4.845 | - | - | - | no recorded work in 2017-2025 |
| Bakhri | MRL01-BAKHRI T02 TO NISHARA (VR4) | 3.8 | - | - | - | no recorded work in 2017-2025 |
| Baliya | L027-TAJPUR TO SAHPUR (VR6) | 3.375 | 2017-03 to 2017-03 | surface | - | work recorded, but too few seasons before or after it to compare |
| Baliya | L030 - TO1 TO MAJHANPUR (VR10) | 1.551 | 2017-11 to 2017-11 | surface | -2.1 | work recorded; images changed the expected way at that time |
| Baliya | MRL01-NH31 INIAR DHALA TO RAHATPUR (VR7) | 2.47 | - | - | - | no recorded work in 2017-2025 |
| Baliya | MRL03-CHECHIYARI BRIZE TO BISUNPUR | 5.241 | - | - | - | no recorded work in 2017-2025 |
| Baliya | T-O2  - SAIDPUR | 9.83 | 2017-06 to 2017-08 | surface | -1.4 | work recorded; no clear change in the images |
| Barauni | T01 NH - SABAURA | 4.68 | 2017-07 to 2017-11 | surface | -0.1 | work recorded; no clear change in the images |
| Begusarai | L058-L026 Parna Masjid To Harizen Tola (TRACK20) | 0.591 | - | - | - | no recorded work in 2017-2025 |
| Begusarai | MRL01-T01 TO BANBADA (TRACK5) | 5.49 | 2021-04 to 2021-05 | surface | +2.6 | work recorded; images changed the other way |
| Begusarai | MRL02-BHAGWANPUR TO NEEMA (ODR2) | 13.05 | 2021-04 to 2021-07 | surface | -0.9 | work recorded; no clear change in the images |
| Begusarai | T09-T03 NH-31 TO AJHOUR MAHTO TOLA (ODR5) | 13.93 | 2024-09 to 2024-09 | completed | -0.7 | work recorded; no clear change in the images |
| Bhagwanpur | JAGDISHPUR - BUCHAULI | 1.871 | 2020-03 to 2021-02 | surface | -4.1 | work recorded; images changed the expected way at that time |
| Bhagwanpur | L027-L026 to Katharia (VR27) | 2.153 | 2018-03 to 2018-03 | surface | +3.1 | work recorded; images changed the other way |
| Bhagwanpur | L030-T02 to Raghunandanpur (VR30) | 1.356 | 2019-02 to 2019-02 | surface | -1.3 | work recorded; no clear change in the images |
| Bhagwanpur | L031-L029 To Dadpur (VR31) | 1.947 | 2017-06 to 2017-12 | surface | -0.3 | work recorded; no clear change in the images |
| Bhagwanpur | L032-T02 To Mahespur (VR32) | 4.95 | 2017-03 to 2017-12 | surface | - | work recorded, but too few seasons before or after it to compare |
| Bhagwanpur | L038 - Issapur To Samastipur Siman (VR38) | 11.861 | - | - | - | no recorded work in 2017-2025 |
| Bhagwanpur | L039-T02 To Tajpur (VR39) | 0.517 | 2019-02 to 2019-02 | surface | -0.8 | work recorded; no clear change in the images |
| Bhagwanpur | MRL16-BHAGWANPUR CHOWK TO LAHARPUR TAK | 5.07 | 2024-10 to 2025-01 | completed | -0.5 | work recorded; no clear change in the images |
| Cheriabariarpur | L025-T01 LAHAR PUR (ODR4) | 0.642 | - | - | - | no recorded work in 2017-2025 |
| Cheriabariarpur | L043-SAKARBASA SRIPUR ROAD TO BHITIARAHI (VR) | 1.222 | 2019-03 to 2019-03 | surface | +1.1 | work recorded; no clear change in the images |
| Cheriabariarpur | L045-SHAHPUR PWD ROAD TO BEECHTOLA (VR2) | 2.445 | - | - | - | no recorded work in 2017-2025 |
| Chorhani | L031-T01 TO SAHURI (ODR2) | 1.073 | - | - | - | no recorded work in 2017-2025 |
| Dandari | BAKHARI-BALLIA ROAD - SUGHRAN | 5.415 | 2017-02 to 2018-03 | surface | - | work recorded, but too few seasons before or after it to compare |
| Dandari | L029-Hardia Mahipa tol pubari tol to Mahipa tol (VR10) | 1.742 | - | - | - | no recorded work in 2017-2025 |
| Dandari | L030-L027 TO YADAV TOLA (VR13) | 0.885 | - | - | - | no recorded work in 2017-2025 |
| Dandari | L031-T01 TO MENHA TAKURBADI (VR14) | 1.892 | - | - | - | no recorded work in 2017-2025 |
| Dandari | L032-T03 TO BISANPUR PURBARI TOL (VR15) | 1.823 | - | - | - | no recorded work in 2017-2025 |
| Dandari | L033-L028 TO RAM TOLA (VR16) | 1.235 | - | - | - | no recorded work in 2017-2025 |
| Dandari | L034-KATARMALA NORTH TO NONIYA TOLA (VR17) | 1.189 | - | - | - | no recorded work in 2017-2025 |
| Garhpura | L026-T02 TO BHUIDHARA MUSHARI TOL (VR7) | 3.037 | 2017-02 to 2017-02 | surface | - | work recorded, but too few seasons before or after it to compare |
| Garhpura | MRL01-RAJAUR POKHAR TO KUWARTOLI VIA KARIAWAN | 3.485 | 2021-01 to 2021-01 | surface | -0.7 | work recorded; no clear change in the images |
| Khodwantpur | L029 - T02 TO MOHAN PUR (VR8) | 1.315 | 2017-02 to 2020-08 | surface | - | work recorded, but too few seasons before or after it to compare |
| Khodwantpur | L031-T02 TO MALMALA MEGHAUL SCHOOL TOLA (VR10) | 2.954 | 2017-02 to 2017-02 | surface | - | work recorded, but too few seasons before or after it to compare |
| Khodwantpur | L033-BARIARPUR MASURAJ ROAD TO PUBARI TOL (VR15) | 1.75 | 2020-08 to 2020-08 | surface | +0.8 | work recorded; no clear change in the images |
| Khodwantpur | MRL01-T02 TO DAULAT PUR KOTHI (VR9) Chowk Salauna to Jana | 5.02 | 2021-01 to 2021-03 | surface | +0.2 | work recorded; no clear change in the images |
| Mansurchak | L027-Agapur T01 to Navtol (VR27) | 1.72 | 2019-02 to 2019-03 | surface | -1.0 | work recorded; no clear change in the images |
| Mansurchak | L039 - T01 Chabilapur to Barkurwa (VR39) | 2.699 | - | - | - | no recorded work in 2017-2025 |
| Mansurchak | PWD RD  - MOKARIR | 1.26 | 2017-03 to 2017-03 | surface | - | work recorded, but too few seasons before or after it to compare |
| Matihani | L026  - LAVERCHAK BHABHAN TOLA | 5.06 | 2018-03 to 2018-03 | surface | +0.0 | work recorded; no clear change in the images |
| Matihani | L033 - Nakti Singh Tola | 2.13 | 2019-03 to 2019-03 | surface | +1.1 | work recorded; no clear change in the images |
| Matihani | L038-Jagatpura To Minapur Ramdiri-1 (TRACK18) | 1.223 | 2018-03 to 2018-03 | surface | +1.7 | work recorded; no clear change in the images |
| Matihani | L040-Jagatpura To Purana Tola  Rachiyahi (TRACK20) | 1.674 | 2019-03 to 2019-03 | surface | +1.7 | work recorded; no clear change in the images |
| Matihani | L041-L021 Dariyapur Dhala To Dariyapur Punarwas (TRACK21) | 0.967 | 2018-03 to 2018-03 | surface | -1.1 | work recorded; no clear change in the images |
| Matihani | MRL03- L023 TO RAMPUR PACHIYARI TOLA (TRACK15) | 7.55 | - | - | - | no recorded work in 2017-2025 |
| Matihani | PWD RD  - SIHMA BARARI BANDOO BASTI | 6.33 | 2017-03 to 2017-03 | completed | - | work recorded, but too few seasons before or after it to compare |
| Matihani | T01 - KASIMPUR | 7.76 | 2019-03 to 2019-03 | surface | +0.7 | work recorded; no clear change in the images |
| Matihani | T01 PWD ROAD - MANNIAPPA | 3.01 | - | - | - | no recorded work in 2017-2025 |
| Nawkothi | L022-T02 TO KARAITAR (VR5) | 0.975 | 2019-01 to 2019-03 | surface | -3.4 | work recorded; images changed the expected way at that time |
| Nawkothi | T01-PASARA TO SAMSA (ODR1) | 14.95 | 2025-03 to 2025-11 | completed | - | work recorded, but too few seasons before or after it to compare |
| Sahebpur Kamal | L021-NH TO RAHUA (ODR4) | 1.291 | 2017-02 to 2017-02 | surface | - | work recorded, but too few seasons before or after it to compare |
| Sahebpur Kamal | L024-PWD Road to Sabdalpur (VR24) | 0.964 | 2017-02 to 2017-11 | surface | - | work recorded, but too few seasons before or after it to compare |
| Sahebpur Kamal | L026-T02PWD Road to Mogalsarai (VR5) | 0.508 | 2017-03 to 2017-03 | surface | - | work recorded, but too few seasons before or after it to compare |
| Sahebpur Kamal | L030-PWD ROAD BAKHARI -KHAGARIYA TO RAJOURA WEST (VR14) | 1.447 | 2017-11 to 2017-11 | surface | +0.3 | work recorded; no clear change in the images |
| Sahebpur Kamal | L031-L030 to Govindpur (VR31) | 0.995 | 2017-03 to 2017-03 | surface | - | work recorded, but too few seasons before or after it to compare |
| Sahebpur Kamal | L037-T02 TO SANDALPUR (VR20) | 1.75 | - | - | - | no recorded work in 2017-2025 |
| Sahebpur Kamal | L039-L032 TO BAJRANG CHOWK (VR22) | 1.339 | 2017-11 to 2019-01 | surface | +0.2 | work recorded; no clear change in the images |
| Sahebpur Kamal | L040-PWD PATH TO HIRA TOL (VR23) | 0.569 | 2017-03 to 2017-11 | surface | - | work recorded, but too few seasons before or after it to compare |
| Sahebpur Kamal | L041-L028 TO PUBARI TOLA (VR41) | 0.513 | 2017-02 to 2017-02 | surface | - | work recorded, but too few seasons before or after it to compare |
| Sahebpur Kamal | L042 - L048 to Babhan Tola (VR42) | 0.512 | - | - | - | no recorded work in 2017-2025 |
| Sahebpur Kamal | L043 - L048 TO KAMAL TOLA | 0.549 | - | - | - | no recorded work in 2017-2025 |
| Sahebpur Kamal | MRL02-RAILWAY CROSSING NAYATOLA TO CHOKI | 4.86 | 2021-08 to 2021-08 | surface | +0.0 | work recorded; no clear change in the images |
| Shamho Akha Kurha | L022-T01 to Sarlahi purwari tola (VR2) | 2.605 | 2017-06 to 2017-06 | surface | -5.8 | work recorded; images changed the expected way at that time |
| Shamho Akha Kurha | T01 - JAGAN SAIDPUR | 1.67 | 2019-02 to 2019-02 | surface | +1.3 | work recorded; no clear change in the images |
| Teghara | L030 - NH-28 to Kasba (VR30) | 0.57 | 2017-12 to 2017-12 | surface | -1.1 | work recorded; no clear change in the images |

## A note on the records

22 of the 100 roads in the monthly reports show their completed length rising while the surface-layer column stays at 0 km throughout. All of them were sanctioned in 2020-2021 or later (PMGSY-III upgrades), so this looks like how the report is filled in for that scheme rather than anything about the roads. For these roads the test uses the completed length to date the work.
