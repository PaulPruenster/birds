# Stand der Analysen – Zusammenfassung (Stichpunkte)

*Stand: 15.12.2026. Datengrundlage: `analysis_conf0.5/new_data/` (Waldtypen I/II/III), Filter **Confidence >= 0,8**, Non-Bird-Ausschluss aktiv (`analyze_conf05.py`).*

## Datenbasis
- **13 Geräte / 192.886 Detektionen / 241 Vogelarten** (nach Ausschluss von 5 Nicht-Vogel-Arten: *Canis latrans*, *Alouatta palliata*, *Cebus capucinus*, *Megaptera novaeangliae*, *Potos flavus*).
- Waldtypen: **I = Primärwald**, **II = älterer Sekundärwald**, **III = junger Sekundärwald**.
- Wichtiger Hinweis: 2 Gerätepaaren standen am gleichen Standort (~300 m): **La Bolsa LB02** (`2MA02704` + `2MA05140`, Typ I) und **Hasienda Eldorado** (`2MA03552` + `2MA05139`, Typ III). `2MA05051` (La Bolsa LB01, Typ III) ist ein **anderer** Standort.

## Auswertungen (Ordner)
- **`report_statistics_conf0.8/by_device/`**: berichtsnahe Statistik **pro Gerät** (13 Einheiten; 5/4/4).
- **`report_statistics_conf0.8/by_site/`**: gleiche Statistik **pro Standort** (11 Einheiten; 4/4/3), Gerätepaarungen gepoolt. Methodisch sauberer (weniger Pseudoreplikation).
- Beide enthalten: Top-15-Arten, Artenzahl je Einheit, Kruskal-Wallis + Dunn (Holm), exklusive/gemeinsame Arten, Jaccard, NMDS, Beta-Diversität (Baselga 2010), Grafiken (`figures/`).

## Zentrale Ergebnisse (pro Gerät / pro Standort)
- **Artenzahl (Mittel ± SD):**
  - I: 57,2 ± 26,5 (n=5 Geräte) / **67,2 ± 18,0** (n=4 Standorte)
  - II: 89,8 ± 11,6 (n=4) / 89,8 ± 11,6 (n=4, unverändert)
  - III: 97,5 ± 33,5 (n=4) / **100,3 ± 53,3** (n=3 Standorte)
- **Arten-Union pro Waldtyp:** I = 125, II = 149, III = 193 (gleich in beiden Auswertungen).
- **Signifikanz:** kein signifikanter Unterschied der Artenzahl zwischen Waldtypen.
  - Pro Gerät: Kruskal-Wallis H = 4,843, p = 0,089; Dunn (Holm) alle n.s.
  - Pro Standort: H = 3,341, p = 0,188; Dunn (Holm) alle n.s.
- **Exklusive/gemeinsame Arten (Waldtyp-Ebene):** exklusiv I = 18, II = 16, III = 65; nur I+II = 14, I+III = 9, II+III = 35; alle drei = 84; gesamt = 241.
- **Jaccard-Ähnlichkeit (Waldtyp-Ebene):** I–II = 0,557 (am ähnlichsten), II–III = 0,534, I–III = 0,413 (am unähnlichsten).
- **Beta-Diversität (Baselga 2010, Waldtyp-Ebene):** Turnover dominiert.
  - I–II: β_SOR 0,285 (Turnover 76 %, Nestedness 24 %)
  - I–III: β_SOR 0,415 (Turnover 62 %, Nestedness 38 %)
  - II–III: β_SOR 0,304 (Turnover 66 %, Nestedness 34 %)
  - Multi-Site: β_SOR 0,410, β_SIM 0,283, β_SNE 0,127 (69 % Turnover / 31 % Nestedness).
- **NMDS (Jaccard-Distanz):** Stress-1 = 0,084 (Geräte) / 0,113 (Standorte) → brauchbare 2D-Darstellung; Muster: I und II näher beieinander, III tendenziell abgesetzt, I–III am unterschiedlichsten.
- **Top-Arten (Detektionen, ≥0,8):** 1. *Poliocrania exsul* (49.874), 2. *Ramphastos ambiguus* (29.446), 3. *Synallaxis albescens* (21.650; stark auf wenige Stationen in III konzentriert).

## Interpretation
- **Trend:** Artenzahl steigt von Primärwald über älteren zu jungem Sekundärwald; der junge Sekundärwald hat die meisten exklusiven Arten.
- **Aber:** Der Unterschied ist **nicht statistisch abgesichert** (kleines n, große Streuung). Ergebnis als Trend, nicht als belegter Effekt lesen.
- **Gemeinschaften:** Unterschiede zwischen Waldtypen beruhen überwiegend auf **Artenersatz (Turnover)**, nicht nur darauf, dass artenärmere Waldtypen Teilmengen artenreicherer sind. Nestedness ist vorhanden (v. a. I vs. III), aber kleiner als Turnover.
- **Gerät vs. Standort:** Waldtyp-Zusammensetzung bleibt identisch; standortbezogen verschwindet der I-Ausreißer (2MA02704, 19 Arten) durch Pooling mit dem Paargerät, Typ II bleibt gleich, Typ III wird bei n=3 variabler. Standortbezogene Sicht ist methodisch vorsichtiger.

## Einschränkungen
- Kleine Stichprobe (13 Geräte / 11 Standorte) und ungleiche Gruppengrößen.
- Keine eBird-Costa-Rica-Artenliste als Filter (anders als Bericht) → absolute Artenzahlen nur eingeschränkt mit Bericht vergleichbar.
- Detektionszahlen sind keine Individuenzahlen (beeinflusst durch Ruffrequenz, Aufnahmeaufwand, BirdNET-Erkennung).
- „Exklusiv“ = nur in diesem Waldtyp in diesem Datensatz nachgewiesen (nicht ökologisch endemisch).
- NMDS-Achsen haben keine inhaltliche Einheit; nur relative Abstände interpretieren.

## Wichtige Dateien
- `report_statistics_conf0.8/by_device/` — Auswertung pro Gerät + Grafiken
- `report_statistics_conf0.8/by_site/` — Auswertung pro Standort + Grafiken + Vergleichs-CSVs
- `report_statistics_conf0.8/by_site/comparison_device_vs_site.csv` — direkter Geräte/Standort-Vergleich
- `analysis_conf0.5/analyze_conf05.py` — Hauptpipeline/Filter/Non-Bird-Ausschluss
- `non_bird_detections/` — dokumentierte Nicht-Vogel-Nachweise
