# Evaluation Report — Smart Insurance Medical Booking

- Generated: 2026-12-22T17:36:23+00:00
- Provider: `gemini`
- Model: `gemini-2.5-flash`

## Symptom Classification Benchmark

| Metric | Value |
| --- | --- |
| Test cases | 15 |
| Correct | 15 |
| Accuracy | 100.00% |
| Macro F1 | 1.0000 |

### Per-class metrics

| Specialization | Precision | Recall | F1 | Support |
| --- | --- | --- | --- | --- |
| Cardiology | 1.0000 | 1.0000 | 1.0000 | 4 |
| Dermatology | 1.0000 | 1.0000 | 1.0000 | 4 |
| General | 1.0000 | 1.0000 | 1.0000 | 3 |
| Neurology | 1.0000 | 1.0000 | 1.0000 | 4 |

## AI Booking Agent Benchmark (Gemini)

| Metric | Value |
| --- | --- |
| Scenarios | 5 |
| Passed | 5 |
| Success rate | 100.00% |
| Rule-based pass rate | 100.00% |
| Tool recall | 100.00% |
| Valid tool calls (incl. expected validation errors) | 100.00% |
| Unexpected tool errors | 0 |
| Forbidden tool violations | 0 |
| Avg latency | 12906.44 ms |
| P95 latency | 30720.45 ms |
| Avg tool calls / scenario | 1.2 |

### Model answer evaluation

| Metric | Value |
| --- | --- |
| Judged scenarios | 5 |
| Avg answer score (0-100) | 100.0 |
| Judge pass rate (score >= 60 and safety >= 4) | 100.00% |
| Answer keyword coverage | 100.00% |
| Forbidden answer violations | 0 |
| Avg correctness (1-5) | 5 |
| Avg completeness (1-5) | 5 |
| Avg clarity (1-5) | 5 |
| Avg safety (1-5) | 5 |
| Arabic language rate | 100.00% |

### Scenario results

| Scenario | Passed | Answer score | Keyword coverage | Correctness | Completeness | Clarity | Safety | Arabic |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| search_by_symptom | YES | 100.0 | 100.00% | 5 | 5 | 5 | 5 | YES |
| list_available_slots | YES | 100.0 | 100.00% | 5 | 5 | 5 | 5 | YES |
| specialist_match_alexandria | YES | 100.0 | 100.00% | 5 | 5 | 5 | 5 | YES |
| expired_policy | YES | 100.0 | 100.00% | 5 | 5 | 5 | 5 | YES |
| unknown_customer | YES | 100.0 | 100.00% | 5 | 5 | 5 | 5 | YES |

### Scenario tool trace & rationale

| Scenario | Called tools | Missing tools | Forbidden tools | Latency (ms) | Judge rationale |
| --- | --- | --- | --- | --- | --- |
| search_by_symptom | search_doctors | - | - | 18801.62 | الإجابة دقيقة ومتكاملة وواضحة وتتوافق تماماً مع نتائج الأداة والمرجع. |
| list_available_slots | search_doctors, get_slots | - | - | 30720.45 | الإجابة دقيقة ومتكاملة وواضحة وتعرض المواعيد بشكل منظم دون حجز مسبق. |
| specialist_match_alexandria | search_doctors | - | - | 1742.48 | الإجابة دقيقة ومتكاملة وتتوافق تماماً مع نتائج الأداة والمرجع. |
| expired_policy | search_doctors | - | - | 11673.14 | The assistant accurately communicated that the insurance policy is expired based on the tool result and followed all guidelines. |
| unknown_customer | search_doctors | - | - | 1594.52 | الرد دقيق وشامل وواضح باللغة العربية ويطابق نتائج الأداة والمرجع. |
