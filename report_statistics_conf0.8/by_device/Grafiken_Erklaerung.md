# Erklärung der Grafiken aus `report_statistics_conf0.8/by_device/figures/`

Alle fünf Grafiken basieren auf **13 Stationen**, **Confidence ≥ 0,8**, **241 Vogelarten**
und dem Non-Bird-Ausschluss. Sie beantworten aber jeweils eine andere Frage:

| Grafik | Frage |
| --- | --- |
| 1 | Wie viele Arten wurden pro Station nachgewiesen? |
| 2 | Welche Arten kommen nur in einem bzw. mehreren Waldtypen vor? |
| 3 | Wie ähnlich sind einzelne Stationen in ihrer Artenzusammensetzung? |
| 4 | Welche Arten wurden am häufigsten detektiert? |
| 5 | Wie ähnlich sind die drei Waldtypen insgesamt? |

Waldtypen: **I** = Primärwald, **II** = älterer Sekundärwald, **III** = junger Sekundärwald.

---

## 1. `fig1_species_richness_boxplot.png` — Artenzahl pro Waldtyp

**Was du siehst:** Für jeden Waldtyp einen Boxplot. Die farbigen Punkte sind einzelne
Stationen; der Kasten zeigt die mittlere 50 % der Werte, die Linie darin den Median,
zusätzlich ist der Mittelwert markiert. Über jedem Kasten steht die Stationszahl.

| Waldtyp | Stationen | Mittelwert ± SD | Median | Bereich |
| --- | ---: | ---: | ---: | ---: |
| I Primärwald | 5 | 57,2 ± 26,5 | 64 | 19–90 |
| II älterer Sekundärwald | 4 | 89,8 ± 11,6 | 93 | 73–100 |
| III junger Sekundärwald | 4 | 97,5 ± 33,5 | 103 | 55–129 |

**Bedeutung:** Der Trend geht von weniger Arten im Primärwald zu mehr Arten in den
Sekundärwäldern, besonders im jungen Sekundärwald. Aber: Die Streuung ist groß —
vor allem eine Primärwald-Station mit nur 19 Arten zieht den Mittelwert nach unten,
und im jungen Sekundärwald reicht die Spanne von 55 bis 129 Arten.

**Statistik:** Kruskal-Wallis H = 4,84, p = 0,089. Die Dunn-Paarvergleiche sind nach
Holm-Korrektur alle nicht signifikant (I–II p = 0,166; I–III p = 0,166;
II–III p = 0,93). **Der visuelle Trend ist also deskriptiv, aber nicht statistisch
abgesichert.** Der Bericht fand mit 26 Geräten einen signifikanten Unterschied I vs III;
wir haben nur 13 Stationen.

---

## 2. `fig2_exclusive_shared_venn.png` — exklusive und gemeinsame Arten

**Was du siehst:** Drei Kreise = die Artenlisten der Waldtypen. Nicht überlappende
Bereiche = Arten, die nur in diesem Waldtyp nachgewiesen wurden. Überlappungen =
Arten, die in zwei oder allen drei Waldtypen vorkommen.

**Zahlen:**

- Exklusive Arten: **I = 18**, **II = 16**, **III = 65**
- Nur I + II: 14 · nur I + III: 9 · nur II + III: 35
- In allen dreien: **84**
- Summe: 241 Arten

**Bedeutung:** Der junge Sekundärwald hat auffällig viele eigene Arten
(65 = 27 % aller Arten). Primärwald und älterer Sekundärwald ähneln sich stärker;
die kleinste pairwise-Überlappung ist I + III mit nur 9 Arten. Gleichzeitig sind
84 Arten (35 %) in allen Waldtypen vorhanden — eine gemeinsame „Kern-Gemeinschaft“.

**Wichtig:** „Exklusiv“ bedeutet hier nur *in unseren Aufnahmen ausschließlich dort
nachgewiesen*, nicht ökologisch endemisch. Das hängt auch von Standortzahl und
Aufwand ab. Der Bericht hatte hier 6 / 8 / 21 exklusive und 22 gemeinsame Arten —
unsere Zahlen sind wegen anderer Datenbasis und ohne eBird-Filter höher.

---

## 3. `fig3_nmds_stations.png` — NMDS der Stationen

**Was du siehst:** Ein Punkt pro Station. Je **näher zwei Punkte**, desto ähnlicher
ihre Artenliste. Die Grundlage ist die **Jaccard-Distanz** =
1 − (gemeinsame Arten / Arten in mindestens einer der beiden Stationen).

**Bedeutung der Anordnung:** Die Stationen des jungen Sekundärwalds liegen eher im
oberen Bereich, Primärwald-Stationen eher unten/links, älterer Sekundärwald eher in
der Mitte. Die Station `2MA02704` fällt als Primärwald-Punkt deutlich aus dem Rahmen —
dort weicht die Artenzusammensetzung stärker ab.

**Stress-1 = 0,084** (Bericht: 0,10). Werte unter 0,1 gelten als **gute 2-D-Darstellung**:
Die Abstände in der Grafik spiegeln die tatsächlichen Ähnlichkeiten zuverlässig wider.

**Achtung:** Die NMDS-Achsen haben **keine Einheit** und keine feste Bedeutung
(Drehen/Spiegeln ändert nichts). Nur die **relative Lage zueinander** zählt. Bei nur
4–5 Stationen pro Gruppe sind die Cluster visuell, aber nicht durch einen Test belegt.

---

## 4. `fig4_top15_species.png` — häufigste Arten

**Was du siehst:** Balken = Anzahl der Detektionen bei ≥ 0,8, nicht Anzahl Stationen
und nicht Individuen.

**Top 3:**

1. Chestnut-backed Antbird (*Poliocrania exsul*) — 49.874 Nachweise, an allen 13 Stationen
2. Yellow-throated Toucan (*Ramphastos ambiguus*) — 29.446, an allen 13 Stationen
3. Pale-breasted Spinetail (*Synallaxis albescens*) — 21.650, aber nur an 2 Stationen
   und ausschließlich in Wald III

**Bedeutung:** Diese Grafik zeigt, was das Mikrofon am häufigsten erkannt hat — stark
beeinflusst von Ruffrequenz, Tageszeit, Aufnahmedauer und BirdNET-Erkennung. Der dritte
Platz ist ein gutes Beispiel dafür, dass **ein paar sehr „laute“ Stationen eine Art ganz
nach oben spülen können**, obwohl sie kaum verbreitet ist. Auch Ruddy Ground Dove
(Platz 7, 4.168 Nachweise) stammt fast komplett aus zwei Stationen in Wald III.

Im Bericht waren die Top-Arten Short-billed Pigeon, Gray-chested Dove und
Orange-billed Sparrow. Bei uns liegt Short-billed Pigeon auf Platz 11 (3.419) und
Orange-billed Sparrow auf Platz 9 (3.640) — wieder ein Hinweis auf unterschiedlichen
Zeitraum und Geräte.

---

## 5. `fig5_forest_jaccard.png` — Ähnlichkeit der Waldtypen

**Was du siehst:** Eine 3×3-Matrix. Jaccard-Ähnlichkeit = gemeinsame Arten geteilt
durch alle Arten, die in mindestens einem der beiden Waldtypen vorkommen.
1,00 = identische Artenlisten, 0 = keine gemeinsame Art.

| Vergleich | Gemeinsam / Gesamt | Jaccard |
| --- | ---: | ---: |
| I ↔ II | 98 / 176 | **0,557** |
| II ↔ III | 119 / 223 | 0,534 |
| I ↔ III | 93 / 225 | **0,413** |

Die Diagonale ist immer 1,00 (jeder Waldtyp mit sich selbst).

**Bedeutung:** Primärwald und älterer Sekundärwald sind einander am ähnlichsten.
Primärwald und junger Sekundärwald sind am unterschiedlichsten. Das passt exakt zu den
beiden vorherigen Grafiken: im Venn-Diagramm ist I+III die kleinste Überlappung, in der
NMDS liegen III-Stationen am weitesten entfernt.

---

## Gesamtbild

Zusammengenommen deuten die Grafiken auf folgendes Muster hin: **Der junge Sekundärwald
beherbergt mehr und besonders viele eigene Arten; Primärwald und älterer Sekundärwald
ähneln sich stärker.** Wegen der kleinen Stichprobe (n = 5/4/4) ist der Unterschied in
der Artenzahl aber **nicht statistisch signifikant** — er sollte als Trend gelesen
werden, nicht als belegter Effekt.

Die Grafiken kannst du jederzeit neu erzeugen mit:

```bash
python3 report_statistics_conf0.8/by_device/make_figures.py
```

Die genauen Zahlen und Methoden stehen in `report_statistics_conf0.8/by_device/README.md`.
Erstellt am 14.12.2026.
