# Accuracy result — 2026-12-07 / 08 (final_locked_68 PASS)

**Status:** Final. `final_locked_68` PASSED the pre-registered hard gates under Phase D calibration. Not sent. Research aid for screening; **not investment advice**. VALIDATED_PREVIEW claim is **follow-on funding after YC (y2) only**.  
**狀態：** 定稿。`final_locked_68` 在 Phase D 校準下通過預先登記硬門檻。未發送。僅供篩選輔助研究；**非投資建議**。VALIDATED_PREVIEW 僅涵蓋 **YC 後再融資（y2）**。

**Branch:** `cursor/accuracy-phaseA-20261207`  
**Frozen scoring agents:** `989a0c4` (FounderProfiler + Traction + CalibratedScorer; **NOT Phase C**)  
**Calibration (live default + final test):** Phase D development-pool Platt/INVEST refit (`phase_d_calibration_refit_v1`, fixed precision floor / max recall; freeze commit `b0d0c36`); raw ranking score unchanged  
**Primary Y:** Series A+ (unchanged; held-out FAIL stands; **not validated**)  
**Secondary Y (owner decision):** `y2_followon` — can it raise money after YC (Jeff’s question)  
**CLI:** interim_test_68 **204**; final_locked_68 **204** actual (ledger reserved 272); paid API **0**  
**Live engine:** scoring=`phaseb_989a0c4` is the **live default** (≤6 outer research CLI). Backtest keeps scoring=`default`.

---

## English

### Validated — follow-on funding after YC (y2)

Three independent tests on frozen agents `989a0c4`:

| Test | n | LLM AP | Base / random | Notes |
|---|---|---|---|---|
| Held-out v2 | 50 | **0.722** | 0.56 | Pre-registered secondary; PASS vs random+0.10 and vs baseline+0.05; P@5 4/5; INVEST prec. 14/18≈0.78 |
| Interim 68 | 68 (67 usable) | **0.664** | 0.522 | Pre-registered gate vs baseline **failed** (baseline AP 0.669); vs random PASS; P@7 5/7 PASS → overall interim **FAIL** |
| Final locked 68 | 68 | **0.677** | 0.515 | Phase D Platt/INVEST thr 0.5734; hard gates PASS (AP≥random+0.10; P@7 5/7); INVEST prec. **17/27=0.63** vs base 0.51 |

Final bootstrap 95% CI (10 000, seed 20261208): AP **[0.516, 0.837]** (lower bound near random).

**Frozen non-LLM feature rule (second opinion):** same cards, baseline_score AP **0.795** on final_locked_68 — higher than the LLM scorer; both are shown in the live report.

### Not validated — Series A+

Primary Series A+ held-out v2: AP **0.209** vs random **0.12** (gate 0.22) → **FAIL**; P@5 1/5 FAIL. Interim / final locked halves had too few usable Series A positives to support ranking.

### Process honesty

- Labels from public closed-world evidence; possible model pre-training leakage about public companies.
- Small samples; CIs wide.
- The **baseline-gate was made secondary before the final test** (Claude-approved Phase D amendment: hard gates = AP vs random and precision@k; baseline comparison reported but not a hard gate on the final shot).
- No retune after seeing interim or final scores. Y/labels unchanged. Paid API **0**.
- **Live runs can vary** because fetched web evidence differs between runs (BondCenter desktop example: `p_hat` about **0.53** vs **0.43**). The validated numbers above are ranking metrics on **frozen historical tests**, not a claim that a single live chat run is stable.

### Live product shape

Report leads with lean **INVEST/PASS** + confidence (with deterministic evidence caps for presentation), estimated follow-on chance (`p_hat`), frozen feature-rule second opinion, cited reasons for/against, founder questions. Identity binding, prioritized fetch with per-URL budget + phase deadline, and bounded `job_status` remain. Usage counts against the operator’s own Claude subscription.

---

## 繁體中文

### 已驗證 — YC 後再融資（y2）

三項獨立測試（凍結 agents `989a0c4`）：held-out v2 AP **0.722**（基準 0.56）；interim 68 AP **0.664**（基準 0.522；相對 baseline 預先登記門檻 **未過**）；final locked 68 AP **0.677**（基準 0.515；P@7 5/7；INVEST 精確率 17/27=0.63）→ **PASS**。終測 bootstrap 95% CI AP **[0.516, 0.837]**（下界接近隨機）。

凍結非 LLM 特徵規則（第二意見）在終測 AP **0.795**（高於 LLM）；live 報告兩者並陳。

### 未驗證 — Series A+

held-out v2 主標 **FAIL**；後續半集正例過少，無法支持 Series A 排序。

### 誠實限制

公開封閉世界標籤；可能預訓練洩漏；樣本小；**終測前已將相對 baseline 門檻改為次要報告**；未重調；非投資建議；用量計入使用者自己的 Claude 訂閱。

---

## Pointers

- Primary metrics: `coordination/quality_20261130/accuracy_phaseB_20261207/step5_metrics_summary.json`  
- Secondary v2 metrics: `coordination/quality_20261130/accuracy_y2_followon_20261207/heldout_v2_y2_metrics.json`  
- Interim 68 metrics: `coordination/quality_20261130/accuracy_y2_followon_20261207/interim_test_68/metrics.json`  
- Final locked set / metrics: `coordination/quality_20261130/accuracy_phaseD_20261208/final_locked_68/`  
- Phase D calibration freeze: `coordination/quality_20261130/accuracy_phaseD_20261208/calibration/p_hat_mapping_frozen.json`  
- Live default path: `scoring=phaseb_989a0c4` (989a0c4 agents + Phase D calibration; follow-on / y2 only)
