# HWS 3.0.2：1918年春季 Canonical 推演报告

**Scenario:** `HWS3.0.2-ATL-1918-SPRING-R1`  
**Period:** 1918-03-01 — 1918-05-31  
**Mode:** `actual_monte_carlo_run_custom_worldline_federate_extension`  
**Samples:** 200,000 / 200,000  
**Master seed:** `3180301`  
**Source freeze:** `1918-02-28 PORTOFERRAIO PEACE-SIGNED STATE`  
**Canonical end state:** `1918-05-31 PORTOFERRAIO PEACE-EFFECTIVE / SPRING EXECUTION STATE`

## Canonical legal sequence

- Prussia ratifies: 1918-03-08
- Russia ratifies: 1918-03-11
- France ratifies: 1918-03-19
- Ottoman Empire ratifies: 1918-03-21
- Austria ratifies: 1918-03-28
- Bulgaria ratifies: 1918-04-25
- Final exchange / treaty effective: **1918-05-04**

The canonical medoid contains no major armistice incident and no resumption of continental war. Bulgaria is the final principal ratification bottleneck.

## Canonical implementation state at 1918-05-31

French occupation transfer: Potsdam transferred to Prussian administration; Spandau, Hennigsdorf and Oranienburg remain in the French occupation/withdrawal schedule.

Russian withdrawal from Austrian territory: Stanislau and adjacent areas transferred; Chernivtsi, Brody and Lutsk remain pending.

Russian withdrawal from Ottoman territory: no full territorial transfer completed by May 31; Erzincan, Erzurum and Trabzon remain pending while evacuation planning/logistics proceed.

Serbian and Montenegrin restored administrations are functioning. Macedonia boundary implementation commission is active. Ottoman eastern reform commission and provisional Straits commercial-navigation rules are active. Mass POW exchange is underway.

## End-May effective personnel

| Front/system | 1918-02-28 | Canonical 1918-05-31 | Released from effective front strength |
|---|---:|---:|---:|
| France–Rhine Berlin system | 1,061,000 | 841,424 | 219,576 |
| Prussian Berlin system | 389,000 | 336,551 | 52,449 |
| Austrian eastern front | 999,000 | 774,248 | 224,752 |
| Russian Southwestern Front | 1,600,000 | 1,321,920 | 278,080 |

Elba: broad mobilized-system headcount 3,058; active-duty statistical headcount 2,280. The two archive accounting conventions remain separate.

## Political / social canonical state

France enters controlled war-industry conversion without a canonical spring general strike. Prussia experiences visible nationalist/veteran political mobilization without regime crisis. Austria's constitutional reform machinery continues, but the canonical medoid does not produce a final federal settlement or a public constitutional settlement conference before the end of May. Russia establishes a land-reform/land-policy commission; the February Compromise and National Confidence Government survive the spring without mass army mutiny or regime collapse. Ottoman treaty implementation proceeds without a canonical central-government obstruction crisis; Bulgaria ratifies late but does not enter a regime crisis.

Elba creates a temporary treaty-implementation secretariat, while the much less probable path of becoming a permanent international conference capital is not realized.

## Health contingency

The canonical medoid contains a spring influenza emergence somewhere in the wider world but no established European mild-wave state by May 31 and no sustained Elban cluster. This ATL timing is not copied mechanically from real history; transport and troop-movement topology differs from the real 1918 war.

## Ensemble frequencies

| Outcome | Frequency |
|---|---:|
| All principal ratifications by 31 Mar | 15.45% |
| All principal ratifications by 30 Apr | 53.82% |
| All principal ratifications by 31 May | 74.24% |
| Treaty effective by 31 May | 67.75% |
| Major continental war resumption | 0.370% |
| Local armistice incident | 4.99% |
| Prussian nationalist mobilization | 63.45% |
| French general strike | 8.08% |
| Austrian regime crisis | 7.93% |
| Russian February Compromise survives | 93.64% |
| Russian systemic regime collapse | 0.56% |
| European mild influenza wave by 31 May | 47.59% |
| Sustained Elban influenza cluster | 17.09% |

## Robustness

Five additional 50,000-sample RDM perturbation ensembles varied ratification speed, implementation speed, social strain and influenza transmissibility. Treaty effectiveness by end-May ranged from 58.65% to 75.63%; spring major-war resumption remained below 0.5%. Canonical effective dates in the perturbed medoids ranged from late March to late May. Therefore the spring transition from signed peace to effective peace is robust at the macrostate level; the exact date and the number of territories transferred before May 31 are materially sensitive.

## Archive discipline

The bundled `run_synthetic_scenario` demo was not used to generate Canonical probabilities. This run is a custom 1918-spring worldline federate extension constrained by the 1918-02-28 HWS state, using deterministic RNG substreams, 200,000 actual samples, explicit legal-state separation, joint high-dimensional clustering, actual-sample weighted medoid selection and final HWS state validation.
