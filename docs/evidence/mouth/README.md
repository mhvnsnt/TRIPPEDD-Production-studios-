# Evidence — mouth

Rendered frames and the measurements that produced them, committed so that
**every agent and every CI runner can see them**, not just the container that
made them. `renders/` stays gitignored; these are downscaled copies with the
source hash recorded, published by `tools/publish_evidence.py`.

| frame | source sha256[:8] | rendered |
|---|---|---|
| `01_REST_front.png` | `5f011ed3` | 900x900 |
| `01_REST_mouth.png` | `159c8404` | 900x900 |
| `01_REST_profile.png` | `5aabc7b1` | 900x900 |
| `02_OPEN_front.png` | `28b2e158` | 900x900 |
| `02_OPEN_mouth.png` | `891c86be` | 900x900 |
| `02_OPEN_profile.png` | `03c8ad8b` | 900x900 |
| `03_WIDE_front.png` | `dff02f3c` | 900x900 |
| `03_WIDE_mouth.png` | `4fbf9b8d` | 900x900 |
| `03_WIDE_profile.png` | `90507bdb` | 900x900 |
| `04_AA_front.png` | `db6e1a92` | 900x900 |
| `04_AA_mouth.png` | `425ef6d9` | 900x900 |
| `04_AA_profile.png` | `a556b75b` | 900x900 |
| `05_OH_front.png` | `fd401671` | 900x900 |
| `05_OH_mouth.png` | `3077dc18` | 900x900 |
| `05_OH_profile.png` | `94c2c068` | 900x900 |
| `06_EE_front.png` | `dfd0560d` | 900x900 |
| `06_EE_mouth.png` | `33dba620` | 900x900 |
| `06_EE_profile.png` | `6edc0fec` | 900x900 |
| `07_MM_front.png` | `0a90e956` | 900x900 |
| `07_MM_mouth.png` | `0711faf8` | 900x900 |
| `07_MM_profile.png` | `86486e3f` | 900x900 |
| `08_FF_front.png` | `c1400728` | 900x900 |
| `08_FF_mouth.png` | `304fbc73` | 900x900 |
| `08_FF_profile.png` | `5ec3e3ec` | 900x900 |
| `09_BLINK_front.png` | `e427db5a` | 900x900 |
| `09_BLINK_mouth.png` | `2fee7a27` | 900x900 |
| `09_BLINK_profile.png` | `8c187c40` | 900x900 |
| `10_SMILE_front.png` | `0ed569ef` | 900x900 |
| `10_SMILE_mouth.png` | `db2c772a` | 900x900 |
| `10_SMILE_profile.png` | `c8ce9e95` | 900x900 |

## Measured, per pose

Rays are fired at the mouth and classified by the MATERIAL each one lands on.
Material identity cannot be fooled by a hole in the wrong place; a plane test can.

| pose | jaw | lip gap (% head height) | skin | cavity | teeth | gum | tongue |
|---|---|---|---|---|---|---|---|
| 01_REST | 0° | 0.00% | 97.7 | 1.3 | 0.8 | 0.0 | 0.1 |
| 02_OPEN | 18° | 10.71% | 65.2 | 19.2 | 5.4 | 3.4 | 6.8 |
| 03_WIDE | 31° | 13.32% | 48.4 | 28.5 | 8.7 | 6.1 | 8.4 |
| 04_AA | 23° | 12.36% | 57.8 | 25.1 | 6.5 | 4.3 | 6.3 |
| 05_OH | 15° | 9.89% | 73.0 | 13.6 | 4.7 | 2.2 | 6.5 |
| 06_EE | 6° | 4.26% | 86.3 | 8.6 | 2.2 | 0.7 | 2.3 |
| 07_MM | 0° | 0.00% | 99.8 | 0.2 | 0.0 | 0.0 | 0.0 |
| 08_FF | 5° | 3.30% | 89.1 | 5.8 | 2.9 | 0.3 | 2.0 |
| 09_BLINK | 0° | 0.00% | 97.7 | 1.3 | 0.8 | 0.0 | 0.1 |
| 10_SMILE | 4° | 2.34% | 91.3 | 5.2 | 1.6 | 0.0 | 1.9 |

## Gate

| check | result | detail |
|---|---|---|
| REST reads as a closed mouth | **FAIL** | cavity 1.3% + tongue 0.1% of the mouth area |
| REST shows at most a hint of upper teeth | PASS | teeth 0.8% |
| OPEN parts the lips | PASS | gap 10.71% of head height vs 0.00% at rest |
| WIDE shows real teeth | PASS | teeth 8.7% |
| WIDE shows the tongue | PASS | tongue 8.4% |
| WIDE shows cavity behind them | PASS | cavity 28.5% |
| OH and EE are different mouths | PASS | OH gap 0.0834 vs EE gap 0.0359 |
| MM closes the mouth | PASS | cavity 0.2% |

**Physical gate: FAIL** — 7 of 8 checks pass.

**Visual gate: PENDING.** A passing physical gate is not a passing model — these exact numbers went green on a frame whose crowns still read as separate pegs. VISUAL_FAIL outranks the measurements; PENDING is not PASS.


### 01 REST front

![01_REST_front.png](01_REST_front.png)


### 01 REST mouth

![01_REST_mouth.png](01_REST_mouth.png)


### 01 REST profile

![01_REST_profile.png](01_REST_profile.png)


### 02 OPEN front

![02_OPEN_front.png](02_OPEN_front.png)


### 02 OPEN mouth

![02_OPEN_mouth.png](02_OPEN_mouth.png)


### 02 OPEN profile

![02_OPEN_profile.png](02_OPEN_profile.png)


### 03 WIDE front

![03_WIDE_front.png](03_WIDE_front.png)


### 03 WIDE mouth

![03_WIDE_mouth.png](03_WIDE_mouth.png)


### 03 WIDE profile

![03_WIDE_profile.png](03_WIDE_profile.png)


### 04 AA front

![04_AA_front.png](04_AA_front.png)


### 04 AA mouth

![04_AA_mouth.png](04_AA_mouth.png)


### 04 AA profile

![04_AA_profile.png](04_AA_profile.png)


### 05 OH front

![05_OH_front.png](05_OH_front.png)


### 05 OH mouth

![05_OH_mouth.png](05_OH_mouth.png)


### 05 OH profile

![05_OH_profile.png](05_OH_profile.png)


### 06 EE front

![06_EE_front.png](06_EE_front.png)


### 06 EE mouth

![06_EE_mouth.png](06_EE_mouth.png)


### 06 EE profile

![06_EE_profile.png](06_EE_profile.png)


### 07 MM front

![07_MM_front.png](07_MM_front.png)


### 07 MM mouth

![07_MM_mouth.png](07_MM_mouth.png)


### 07 MM profile

![07_MM_profile.png](07_MM_profile.png)


### 08 FF front

![08_FF_front.png](08_FF_front.png)


### 08 FF mouth

![08_FF_mouth.png](08_FF_mouth.png)


### 08 FF profile

![08_FF_profile.png](08_FF_profile.png)


### 09 BLINK front

![09_BLINK_front.png](09_BLINK_front.png)


### 09 BLINK mouth

![09_BLINK_mouth.png](09_BLINK_mouth.png)


### 09 BLINK profile

![09_BLINK_profile.png](09_BLINK_profile.png)


### 10 SMILE front

![10_SMILE_front.png](10_SMILE_front.png)


### 10 SMILE mouth

![10_SMILE_mouth.png](10_SMILE_mouth.png)


### 10 SMILE profile

![10_SMILE_profile.png](10_SMILE_profile.png)

