# 890571 reproduction · code: snapshots/v0.3.0_pre_blind

| Case | LinkRAG answer | First failing stage | All failing |
|---|---|---|---|
| B01 | supported: Under tender N-21/180/2025-DIC, clause 9.4 (no applicable amendment), the annual turnover requirement for the bidder bidding for the lot (no as-of dat | **pdf_table_extraction** | pdf_table_extraction, retrieval, amendment_applicability, answer_generation |
| B02 | supported: No, for the annual turnover criterion only. Under tender N-21/180/2025-DIC, clause 9.4 (no applicable amendment), the requirement for the bidder biddi | **pdf_table_extraction** | pdf_table_extraction, retrieval, amendment_applicability, answer_generation |
| B03 | supported: No, for the annual turnover criterion only. Under tender N-21/180/2025-DIC, clause 9.4 (no applicable amendment), the requirement for the bidder biddi | **pdf_table_extraction** | pdf_table_extraction, authority_attribution, retrieval, amendment_applicability, answer_generation |
| B06 | supported: Under tender N-21/180/2025-DIC, clause 7.18.3 (no applicable amendment), the earnest money deposit (bid security) requirement for a bidder in the cate | **authority_attribution** | authority_attribution, amendment_applicability, answer_generation |
| B11 | supported: Under tender N-21/180/2025-DIC, clause 9.4 (no applicable amendment), the annual turnover requirement for a bidder in the category 'mse' bidding for t | **pdf_table_extraction** | pdf_table_extraction, retrieval, amendment_applicability, answer_generation |
