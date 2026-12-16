# Treffen mit Professor – kurze Zusammenfassung (Stichpunkte)

*Stand: 16.12.2026. Datenbasis: `analysis_conf0.5/new_data/`, Confidence >= 0,8, 13 Geräte = 11 Standorte nach Pooling, 241 Vogelarten (Non-Birds ausgeschlossen). Waldtypen: I = Primärwald, II = älterer Sekundärwald, III = junger Sekundärwald.*

## 1. Was ich gemacht habe
- BirdNET-Detektionen auf **>= 0,8** gefiltert und fünf Nicht-Vogel-Arten ausgeschlossen (*Canis latrans*, *Alouatta*, *Cebus*, *Megaptera*, *Potos*).
- Berichtsstatistik (PamLaGam2025+) nachgerechnet: Top-Arten, Artenzahl, Kruskal-Wallis/Dunn, Jaccard/NMDS, exklusive/gemeinsame Arten.
- Zwei Versionen gerechnet: **pro Gerät** (13 Einheiten) und **pro Standort** (11 Einheiten; zwei Gerätepaare am selben Standort gepoolt: La Bolsa LB02 I und Hasienda Eldorado III; `2MA05051` ist anderer Standort).
- Zusätzliche ökologische Analysen: PERMANOVA/PERMDISP, Within-/Between-Jaccard, Indikatorarten (IndVal), SIMPER, NODF-Nestedness, Artenakkumulation, Dominanz/Evenness, Tagesverlauf.
- Beta-Diversität nach Baselga (2010) in Turnover und Nestedness zerlegt.

## 2. Zentrale Ergebnisse
- **Artenzahl (pro Standort, Mittel ± SD):** I 67,2 ± 18,0 (n=4), II 89,8 ± 11,6 (n=4), III 100,3 ± 53,3 (n=3). Trend I < II < III, aber **nicht signifikant** (Kruskal-Wallis p = 0,188). Pro Gerät ebenfalls n.s. (p = 0,089).
- **Arten-Union pro Waldtyp:** I 125, II 149, III 193; insgesamt 241.
- **Exklusive/gemeinsame Arten:** I 18, II 16, III 65 exklusiv; 84 in allen drei Waldtypen. Typ III hat deutlich die meisten eigenen Arten.
- **Ähnlichkeit:** Jaccard Waldtyp-Ebene I–II 0,557, II–III 0,534, I–III 0,413. Standorte innerhalb desselben Typs ähnlicher (0,442) als zwischen Typen (0,366).
- **NMDS:** Stress-1 0,084 (Geräte) bzw. 0,113 (Standorte) → brauchbare Ordination; I und II liegen näher, III ist abgesetzt/heterogener.
- **PERMANOVA:** pseudo-F = 1,91, R² = 0,323, **p = 0,007** → Gemeinschaftszusammensetzung unterscheidet sich signifikant zwischen Waldtypen. PERMDISP n.s. (p = 0,256), also kein reiner Streuungseffekt.
- **Beta-Diversität (Baselga):** Turnover dominiert (Multi-Site β_SIM = 0,283 vs. β_SNE = 0,127; 69 % Turnover / 31 % Nestedness). I–III ist am unähnlichsten (β_SOR = 0,415).
- **Nestedness (NODF):** 66,2 vs. Nullmodell 50,4 (z = 24,35, p = 0,002) → zusätzlich klare geschachtelte Struktur.
- **Indikatorarten (IndVal):** 13 signifikante Arten. Typ III z. B. Grey-headed Chachalaca (*Ortalis cinereiceps*, IndVal 1,00), White-tipped Dove (*Leptotila verreauxi*, 0,98), Little Tinamou (*Crypturellus soui*, 0,94); Typ I Western Woodhaunter (*Automolus virgatus*, 0,95), Ochre-crowned Greenlet (*Tunchiornis ochraceiceps*, 0,92); Typ II Northern Bentbill (*Oncostoma cinereigulare*, 0,94), Lesson's Motmot (*Momotus lessonii*, 0,81), Black-hooded Antshrike (*Thamnophilus bridgesi*, 0,77).
- **SIMPER:** Häufige Arten wie *Poliocrania exsul* und *Ramphastos ambiguus* tragen stark zu Unterschieden bei — deskriptiv, aber durch Detektionshäufigkeit beeinflusst.
- **Dominanz/Evenness:** Typ III gleichmäßiger (Shannon 3,04, Evenness 0,58, Top-5-Anteil 53,8 %), Typ I/II dominanter (Top-5 74,2 % / 70,8 %).
- **Artenakkumulation:** Kurven steigen noch an → Sampling nicht gesättigt; mehr Standorte würden vermutlich weitere Arten liefern.
- **Vergleich mit Bericht:** gleiche Richtung (I < II < III; III am artenreichsten/eigenständigsten; NMDS-Stress gut), aber absolute Zahlen und Signifikanz weichen ab. Bericht: 26 Geräte, eBird-Filter, anderer Zeitraum und signifikanter I–III-Unterschied; hier 11 Standorte, kein eBird-Filter, p n.s.

## 3. Interpretation in einem Satz
Der junge Sekundärwald beherbergt die meisten und viele eigene Arten; Primärwald und älterer Sekundärwald ähneln sich stärker. Die Unterschiede sind vor allem echter Artenersatz (Turnover), mit zusätzlicher Nestedness — aber die Artenzahl-Unterschiede sind bei unserer Stichprobe statistisch nicht abgesichert.

## 4. Limitierungen / was ich ansprechen sollte
- Kleine Stichprobe: 11 Standorte (4/4/3), ungleiche Gruppengrößen; dadurch geringe Power keine Signifikanz bei Artenzahl.
- Detektionen sind **keine Individuen**; akustische Detektionen sind autocorreliert und von Rufaktivität/BirdNET abhängig.
- Kein eBird-Costa-Rica-Artenfilter wie im Bericht → absolute Zahlen nicht direkt vergleichbar.
- Zwei Geräte pro Standort (= 300 m) wurden gepoolt; das ist methodisch sauberer als pro Gerät, reduziert aber n.
- Indikatorarten und SIMPER sind mit kleinem n und Detektionsanteilen vorsichtig zu interpretieren.

## 5. Was ich fragen könnte
- Sollten wir die eBird-Liste nachträglich annähern, um besser mit dem Bericht vergleichbar zu sein?
- Soll die Präsentation eher die deskriptiven Muster (Turnover, Indikatorarten) oder die fehlende Signifikanz der Artenzahl betonen?
- Wie sollen die gepoolten Standorte und die fehlende Sättigung der Akkumulationskurven in der Methodik kommuniziert werden?
