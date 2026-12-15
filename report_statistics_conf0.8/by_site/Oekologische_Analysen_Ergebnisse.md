# Ökologische Zusatzanalysen – Ergebnisse (Standort-Ebene, Confidence >= 0,8)

*Datengrundlage:* `report_statistics_conf0.8/by_site/` (11 Standorte, 13 Geräte gepoolt; I=4, II=4, III=3; 241 Arten; Non-Birds ausgeschlossen).  
*Skript:* `ecological_analyses.py` (numpy/scipy/matplotlib).

## 1. PERMANOVA (Gemeinschaftsunterschiede)
- **Frage:** Unterscheiden sich die Artengemeinschaften zwischen Waldtypen insgesamt?
- **Methode:** PERMANOVA auf Jaccard-Distanzen, 999 Permutationen.
- **Ergebnis:** pseudo-F = 1,91, R² = 0,323, p = 0,007.
- **Interpretation:** Signifikanter Unterschied zwischen Waldtypen. Der Waldtyp erklärt ca. 32 % der Variation in der Zusammensetzung. Kleines n (11 Standorte) beachten.
- **Datei:** `permanova_permdisp.csv`

## 2. PERMDISP (Streuungsunterschiede)
- **Frage:** Ist der PERMANOVA-Effekt nur durch unterschiedliche Streuung/Heterogenität bedingt?
- **Ergebnis:** F = 3,56, p = 0,256 (nicht signifikant). Mittlere Distanz zum Zentroid: I = 0,341, II = 0,305, III = 0,391.
- **Interpretation:** Typ III ist tendenziell heterogener, aber nicht signifikant. Kein Hinweis, dass PERMANOVA nur ein Streuungsartefakt ist.
- **Datei:** `permanova_permdisp.csv`

## 3. Within- vs. Between-Forest-Ähnlichkeit (Jaccard)
- **Ergebnis:**
  - innerhalb Waldtyp: Mittel 0,442 (n=15 Paare)
  - zwischen Waldtypen: Mittel 0,366 (n=40)
  - innerhalb I: 0,443 | innerhalb II: 0,502 | innerhalb III: 0,323
  - zwischen I–II: 0,404 | zwischen I–III: 0,296 | zwischen II–III: 0,386
- **Interpretation:** Standorte desselben Waldtyps sind ähnlicher als zwischen Waldtypen. III ist intern am heterogensten; I–III ist das unähnlichste Paar.
- **Dateien:** `within_between_jaccard.csv`, `within_between_jaccard_summary.csv`
- **Grafik:** `figures/fig6_within_between_jaccard.png`

## 4. Indikatorarten (IndVal)
- **Frage:** Welche Arten sind typisch für einen Waldtyp (spezifisch + regelmäßig)?
- **Methode:** IndVal (Dufrêne & Legendre 1997) = A × B, 999 Permutationen.
  - **A (Spezifität):** Anteil der mittleren Detektionen pro Standort im Ziel-Waldtyp relativ zu allen Waldtypen.
  - **B (Fidelity):** Anteil der Standorte im Ziel-Waldtyp, in denen die Art vorkommt.
  - **p-Wert:** Anteil zufälliger Label-Permutationen mit IndVal >= beobachtetem IndVal.
- **Ergebnis:** 13 signifikante Indikatorarten (p < 0,05, IndVal >= 0,5).
  - **Typ III:** *Ortalis cinereiceps* (1,00; p=0,006), *Leptotila verreauxi* (0,98), *Aramides cajaneus* (0,96), *Crypturellus soui* (0,94), *Myiodynastes maculatus* (0,84), *Myiarchus tyrannulus* (0,67).
  - **Typ I:** *Automolus virgatus* (0,95; p=0,018), *Tunchiornis ochraceiceps* (0,92), *Chiroxiphia linearis* (0,84).
  - **Typ II:** *Oncostoma cinereigulare* (0,94; p=0,019), *Momotus lessonii* (0,81), *Thamnophilus bridgesi* (0,77), *Patagioenas subvinacea* (0,75).
- **Interpretation:** Es gibt typassoziierte Arten. Beispiel *Ortalis cinereiceps*: nur in III, in allen III-Standorten (A=1, B=1). Gegenbeispiel *Poliocrania exsul*: an allen 11 Standorten → kein Indikator.
- **Caveat:** kleines n; Detektionen ≠ Individuen (A wird von Detektionshäufigkeit beeinflusst). p-Werte als Hinweise.
- **Dateien:** `indicator_species_indval.csv`, `indicator_species_significant.csv`
- **Grafik:** `figures/fig10_indicator_species.png`

## 5. SIMPER (Beitrag zur Unähnlichkeit)
- **Frage:** Welche Arten treiben Bray-Curtis-Unterschiede?
- **Methode:** Bray-Curtis auf relative Detektionsanteile, gemittelt über Standort-Paare.
- **Ergebnis (Top I–II):** *Poliocrania exsul* 20,8 %, *Ramphastos ambiguus* 11,1 %, *Formicarius analis* 5,9 % ... (Top 10 erklären 63,9 %).
- **Interpretation:** Sehr häufige Arten dominieren die Beiträge. Deskriptiv nützlich, aber stark von Detektionshäufigkeit beeinflusst; nicht als alleiniger Beleg für ökologische Spezialisierung.
- **Dateien:** `simper_bray_curtis.csv`, `simper_top10_per_pair.csv`

## 6. Nestedness (NODF)
- **Frage:** Sind artenärmere Standorte Teilmengen artenreicherer?
- **Ergebnis:** NODF = 66,2 (Zeilen 67,2 / Spalten 66,2), Nullmodell-Mittel = 50,4, SD = 0,65, z = 24,35, p = 0,002 (500 Permutationen).
- **Interpretation:** Deutliche Nestedness-Struktur. Passt zur Baselga-Partitionierung: Turnover dominiert (69 %), aber Nestedness ist real (31 %).
- **Datei:** `nestedness_nodf.csv`
- **Grafik:** `figures/fig11_nestedness_matrix.png` (Präsenz/Absenz-Matrix, nach Füllung sortiert)

## 7. Artenakkumulation (standortbasiert)
- **Ergebnis:** III liegt am höchsten, I am niedrigsten; Kurven steigen bei n=3–4 noch an.
- **Interpretation:** Sampling wahrscheinlich nicht gesättigt; zusätzliche Standorte würden voraussichtlich weitere Arten liefern.
- **Datei:** `species_accumulation.csv`
- **Grafik:** `figures/fig7_species_accumulation.png`

## 8. Dominanz / Evenness (Detektionsanteile)
- **Ergebnis:**
  - I: Shannon 2,39, Evenness 0,50, Simpson 1-D 0,81, Berger-Parker 0,33, Top-5 74,2 %
  - II: Shannon 2,46, Evenness 0,49, Simpson 1-D 0,79, Berger-Parker 0,42, Top-5 70,8 %
  - III: Shannon 3,04, Evenness 0,58, Simpson 1-D 0,90, Berger-Parker 0,28, Top-5 53,8 %
- **Interpretation:** Typ III ist gleichmäßiger verteilt; I/II werden stärker von wenigen Arten dominiert. Caveat: Detektionen ≠ Individuen.
- **Datei:** `dominance_evenness.csv`
- **Grafik:** `figures/fig9_rank_abundance.png`

## 9. Tagesverlauf der Detektionen
- **Ergebnis:** Stündliche Verteilung der Detektionen (>=0,8) pro Waldtyp aus CSV-Zeitstempeln.
- **Interpretation:** Deskriptive Aktivitätsmuster; keine Waldtyp-Vergleichsstatistik gerechnet.
- **Datei:** `time_of_day_detections.csv`
- **Grafik:** `figures/fig8_time_of_day.png`

## Gesamteinordnung
- **Konsistentes Gesamtbild:** Die Waldtypen unterscheiden sich nicht nur in der Artenzahl, sondern auch in der **Gemeinschaftszusammensetzung** (PERMANOVA signifikant, within>between, Indikatorarten, NMDS/Jaccard).
- **Mechanismus:** Überwiegend **Turnover** (Artenersatz), aber mit messbarer **Nestedness**.
- **Robustheit:** Richtung ist stabil (auch standortbezogen); wegen kleinem n und Akustik-Detektionsdaten (nicht Individuen, ungleiche Rufaktivität) sollten p-Werte und Indikatorarten vorsichtig als Hinweise interpretiert werden.
