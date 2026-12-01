# Báo cáo Lab Day 17 — Agent Knowledge Base

**Họ tên:** Ly Thanh Lap · **MSSV:** 2A202603414 · **Provider / model:** `LLM_PROVIDER=openai`, `MODEL_STRONG=gpt-6.2-sol`, `MODEL_FAST=gpt-6.1-terra`

## 0. Đọc repo (mục 0.1)

1. Sáu hệ thống dùng cùng 25 câu, model mạnh và rubric chấm. Năm hệ có retrieval dùng chung prompt sinh đáp án. `closed_book` dùng prompt riêng để đo kiến thức sẵn có. `llm.Usage` giữ bộ đếm theo thread, `llm.imap` cộng số liệu của worker vào thread gọi, còn `benchmark.run_one` chốt số liệu mỗi câu trước khi chấm.
2. Front matter có `url`, `title`, `section`, `prev`, `next`, `links`, `symbols`. Slug lấy từ tên tệp. `next` và `links` phục vụ `follow_links` và các cạnh `NEXT`/`LINKS_TO`. `prev` lưu chiều điều hướng ngược. `symbols` tạo các node API và cạnh `MENTIONS`/`MEMBER_OF`.
3. Có 13 câu `single_hop`, 4 `multi_hop`, 3 `cross_component`, 2 `aggregation`, 2 `unanswerable` và 1 `conflict`. Dự đoán flat dễ thiếu nguồn ở q09–q11 vì một lần lấy top-6 có thể tập trung vào một tính năng hoặc một phía của mâu thuẫn.

## 1. Khám phá corpus

Số liệu từ `python -m tools.explore`.

| Section | Số trang |
|---|---|
| timeline-js | 24 |
| timeline-react | 21 |
| examples | 13 |
| features | 12 |
| installing | 10 |
| basics | 8 |
| best-practices | 7 |
| integrations | 6 |
| about | 5 |
| graph-nexus | 3 |
| site | 1 |
| **Tổng** | **110** |

- **Trang dài nhất:** `graph-nexus-timeline-js-api` (41 246 ký tự), tiếp theo là `graph-nexus-timeline-react-api` (34 757) và `graph-nexus-api` (19 027).
- **Trang ngắn nhất:** `examples-teammessages` (105 ký tự), `examples-projecttimeline` (119), `examples-servicemap` (121).
- **Độ dài trung vị:** 2.836 ký tự, là trung bình của hai độ dài ở vị trí 55 và 56 (2.831 và 2.841 ký tự). Toàn corpus khoảng 444 nghìn ký tự.
- **Cặp gần trùng** (Jaccard shingle 5 từ ≥ 0,5): 17 cặp.
  - Cả 16 cặp khác section đều thuộc `timeline-js` ↔ `timeline-react`. Jaccard thấp nhất là **0,522659** ở cặp `handling-events` (173/331), cao nhất là **0,978431** ở cặp `handling-time` (499/510).
  - 1 cặp nằm cùng section: `graph-nexus-installing-using-graph-nexus-with-react` ↔ `graph-nexus-installing-using-graph-nexus-with-vue` (0,57).
- **Top symbol** (số trang chứa symbol): `Chart.load` (12), `Chart.layout` (10), `Chart.foreground` (8), `Chart.setProperties`, `Chart.expand`, `Graph.neighbours`, `Chart.options`, `Chart.merge` (6 mỗi symbol). Tổng có 266 symbol khác nhau.
- **Trang thiếu metadata:** 76/110 trang không có symbol nào; 24/110 trang không có link nào (24 trang này cũng không có symbol).

Các bản Timeline JS và React có thể chiếm nhiều vị trí bằng nội dung gần giống nhau. q10 cần 2 trang thuộc 2 tính năng, còn q11 cần đối chiếu 3 trang để thấy mâu thuẫn PDF. Trang API dài 41.246 ký tự có nhiều cơ hội xuất hiện trong top-k hơn một trang ví dụ chỉ có 105 ký tự.

## 2. Chunking, BM25, flat RAG

| Câu | Trang gold (rút gọn) | Recall@6 fixed | Recall@6 heading |
|---|---|---|---|
| q01 | WebGL | 1/1 | 1/1 |
| q06 | Self Links, Graph Centrality | 2/2 | 2/2 |
| q09 | Map Mode, Combos | 1/2 | 1/2 |
| q10 | 3D View, Map Mode | 1/2 | 1/2 |
| q11 | PDF Export, Security, Platforms and Dependencies | 2/3 | 3/3 |
| q14 | Timeline JS Migration, Timeline React Migration | 2/2 | 2/2 |
| q18 | Deprecation Process, Upgrading | 1/2 | 1/2 |

Trên 23 câu có gold, recall trung bình tăng từ **92,0% lên 93,5%**. Breadcrumb đưa tên trang và mục cha vào BM25 ngay cả khi đoạn con chỉ ghi “Dependencies” hoặc “None”. Tokenizer giữ tên đầy đủ và tách `GraphNexus.webGLSupport` thành các token như `web`, `gl`, `support`, giúp truy vấn theo tên API lẫn mô tả tự nhiên.

## 3. Agentic loop

| Câu | Số bước | Chuỗi hành động | Dừng vì |
|---|---|---|---|
| q01 | 1 | `answer` | Đủ bằng chứng về `GraphNexus.webGLSupport()` |
| Câu phụ về đích liên kết trong React Migration | 2 | `follow_links(graph-nexus-timeline-react-migration)` → `answer` | Xác nhận đích là `graph-nexus-timeline-js-migration` |
| q24 | 4 | `search` × 4 | Hết ngân sách, không tìm được giá theo seat, từ chối trả lời |

Câu phụ yêu cầu xác minh đích bằng `follow_links`. Khi chỉ hỏi đích mà chưa chỉ định tool, judge chọn `search`, không tìm thêm được đoạn mới và trả lời từ chối. Trong benchmark, q07 dùng `open_page` để đọc đủ các độ đo centrality và tăng từ 0,5 lên 1 điểm. Agentic dùng **2,36 lời gọi/câu**, tăng **1,36** so với flat. Token trung bình tăng từ 2.698/104 lên 5.018/118 (vào/ra), chưa tính judge chấm điểm.

## 4. Compiled wiki

> CONFLICT: PDF export requires PDFKit and can also use SVG-to-PDFKit [graph-nexus-about-security] [graph-nexus-integrations-third-party-libraries] vs `chart.export({ type: 'pdf' })` uses a built-in writer and needs no extra dependency, import, or script tag [graph-nexus-features-pdf-export]

- Đối chiếu nguồn PDF. Mục “Dependencies” của `graph-nexus-features-pdf-export` nói writer tích hợp sẵn, không cần cài thêm. `graph-nexus-about-security` và `graph-nexus-integrations-third-party-libraries` đều nêu PDFKit và SVG-to-PDFKit tùy chọn.
- Wiki có **22 bài**, gộp **16** trang gần trùng và gắn cờ **15** dòng mâu thuẫn. Một trang ghi chú Timeline JS Events trả JSON lỗi và không có facts. Chi phí index đầy đủ là **132 lời gọi**, **319.822 token vào / 58.660 token ra**, ước tính **0,8656 USD** theo giá cấu hình.

## 5. Knowledge graph

Đồ thị chỉ dùng metadata có 398 node, 1.398 cạnh và 0 lời gọi LLM. Lớp deterministic có 1.242 cạnh, lớp derived thêm 156 cạnh `RELATED`.

| Lớp | Node thêm | Cạnh |
|---|---|---|
| Deterministic | 398 (266 Symbol, 110 Page, 11 Section, 11 Object) | 1.242 (434 MENTIONS, 347 LINKS_TO, 256 MEMBER_OF, 110 IN_SECTION, 95 NEXT) |
| LLM | 734 (227 Feature, 125 Option, 124 Value, 100 Component, 60 Method, 39 Library, 35 Mode, 24 Event) | 888 (289 CONFIGURED_BY, 240 PART_OF, 134 REQUIRES, 93 DEFAULT_IS, 65 ALTERNATIVE_TO, 33 IGNORES, 24 INCOMPATIBLE_WITH, 10 REPLACED_BY) |
| Derived | 0 | 1.917 (1.259 MENTIONED_IN, 658 RELATED) |

- Đồ thị đầy đủ có **1.132 node và 4.047 cạnh**. Kiểm lại phản hồi đã lưu thấy **888/888** triple được nhận, 0% bị loại vì ontology và 0% vì evidence. Index ghi nhận 110 lời gọi, 191.749 token vào / 80.914 token ra, ước tính **1,1926 USD**. Một số lượt trích xuất timeout được chạy lại với giới hạn đầu ra thấp hơn. Ba trang cuối dùng thêm chỉ dẫn trích tối đa 8 triple.
- Ba triple hữu ích gồm `3D view —INCOMPATIBLE_WITH→ map mode` (q10, trang 3D View), `pageRank —IGNORES→ Self Links` (q06, trang Self Links), và `PDF export —REQUIRES→ PDFKit` (q11, phía tài liệu Security).
- Triple `chart.export —IGNORES→ extents` thiếu điều kiện đang ở map mode. Câu dẫn xuất hiện trong trang Map Mode nên qua bộ lọc, nhưng PDF Export cho phép `extents: 'chart'` trong ngữ cảnh khác. Kiểm tra trùng văn bản không xác nhận phạm vi của quan hệ.

## 6. GraphRAG

- q11: flat xếp Platforms and Dependencies, Security, Architecture, Nexus Documentation, Chart Export và PDF Export. Recall theo trang là 3/3, nhưng đoạn lấy từ PDF Export thuộc mục “Introduction”. Thiếu mục “Dependencies”, flat chọn phía PDFKit và được 0,5 điểm.
- Graph cũng chạm cả ba trang gold của q11 (PDF Export, Security, Platforms and Dependencies) và đưa chúng vào ngữ cảnh. Các đoạn và triple đã chọn chỉ nêu bằng chứng yêu cầu PDFKit, nên Graph được 0,5 điểm.
- Bỏ ngưỡng hub 40 làm subgraph q11 tăng từ **212 node/447 cạnh** lên **397 node/1.038 cạnh**. Hai lần cho ngữ cảnh và danh sách nguồn giống hệt nhau sau khi xếp hạng, nên dùng chung kết quả sinh đã cache.

## 7. Benchmark

| system | accuracy | gold-page recall | latency (s) | LLM calls | tokens in / out | cost / q (USD) | errors |
|---|---|---|---|---|---|---|---|
| closed_book | 36% | 0% | 13.96 | 1.0 | 2317 / 449 | 0.0091 | 0 |
| flat | 84% | 93% | 15.91 | 1.0 | 2698 / 104 | 0.0064 | 0 |
| agentic | 92% | 92% | 16.62 | 2.4 | 5018 / 118 | 0.0082 | 0 |
| wiki | 74% | 98% | 7.83 | 1.0 | 3743 / 76 | 0.0082 | 0 |
| graph | 80% | 92% | 3.80 | 1.0 | 3046 / 70 | 0.0068 | 0 |
| hybrid | 86% | 98% | 5.09 | 1.0 | 3720 / 74 | 0.0082 | 0 |

1. Theo nhóm câu, Agentic dẫn `single_hop` (96%, q16 nêu đúng thứ tự khôi phục link aggregation theo đáp án chuẩn) và `aggregation` (100%, q07 đọc thêm trang centrality). Wiki dẫn `conflict` (100%, q11). Flat, Agentic, Graph và Hybrid cùng đạt 83% ở `cross_component`, cùng mất nửa điểm ở q14 vì thiếu một phần thông tin migration. Flat, Agentic, Wiki và Hybrid cùng đạt 87,5% ở `multi_hop`. Hybrid phục hồi đủ nguồn và điểm q17 nhờ các đoạn BM25 bổ sung, từ 0 lên 1 so với Graph. Ở `unanswerable`, Agentic, Wiki, Graph và Hybrid đạt 100%. Flat lấy hướng dẫn JavaScript chung để trả lời q25 về Svelte và được 0 điểm. Trên nhóm `multi_hop + cross_component + conflict`, Flat và Hybrid cùng đạt 81,25%, Graph đạt 62,5%.
2. Recall theo trang chỉ đo sự hiện diện của nguồn. Flat và Graph đều có recall 100% ở q11 nhưng thiếu ý writer tích hợp ngay trong phần ngữ cảnh đã chọn. Ngược lại, Flat đạt 1 điểm ở q10 với recall 50% vì đoạn từ trang 3D View đã nêu đầy đủ `view3d` bị bỏ qua khi hiển thị bản đồ. Wiki có recall 100% nhưng 0 điểm ở q21 vì phần ngữ cảnh liệt kê bốn ngôn ngữ WebGL không hỗ trợ trong khi câu hỏi yêu cầu ít nhất năm.
3. Số câu hòa vốn là chi phí index chia cho khoản tiết kiệm trung bình mỗi câu so với Flat, làm tròn lên khi khoản tiết kiệm dương. So với 0,006442 USD/câu của Flat, Wiki đắt thêm 0,001804 USD/câu, Graph thêm 0,000346 và Hybrid thêm 0,001740. Vì cả ba có chi phí lúc hỏi cao hơn và có chi phí index, không có mốc hòa vốn trong lần đo này.
4. Đối chiếu tay năm đáp án flat với tài liệu và rubric, đồng ý với judge **5/5**. q01 = 1 (đúng API WebGL), q06 = 1 (self links không ảnh hưởng PageRank hay degree), q11 = 0,5 (chỉ nêu một phía), q14 = 0,5 (nêu thay đổi giống nhau nhưng thiếu chỉ dẫn từ React sang JS), q24 = 1 (từ chối đúng). Judge cùng model có thể ưu tiên cách diễn đạt quen thuộc hoặc cho điểm cao hơn khi câu trả lời dài và có vẻ đầy đủ. Mẫu đối chiếu nhỏ chưa đo được mức thiên lệch.
5. Bootstrap ghép cặp 1.000 mẫu, mỗi mẫu lấy lại 25 ID có hoàn lại, seed 17 và lấy phân vị 2,5% / 97,5%. So với Flat, chênh lệch và khoảng 95% theo điểm phần trăm là Agentic **+8 [0, 18]**, Wiki **−10 [−26, 6]**, Graph **−4 [−16, 8]** và Hybrid **+2 [−4, 12]**. Cả bốn khoảng đều chứa 0. Với 25 câu, mỗi nửa điểm ở một câu làm điểm chung đổi 2 điểm phần trăm. Mức chênh lệch cần thiết phụ thuộc vào phân bố điểm từng cặp câu.

Benchmark có 150 lượt thành công, mỗi hệ chạy một lần cho mỗi câu. Nhóm mâu thuẫn chỉ có một câu. Chi phí là ước tính từ giá cấu hình (strong 2/10, fast 1/5 USD mỗi triệu token vào/ra), chưa tính lượt chấm, smoke test hoặc các lần thử lại thất bại. Latency trung bình nhạy với các lượt chậm của endpoint. Chẳng hạn, q24 của Flat mất 247,82 giây, còn trung vị của Flat là 4,32 giây.

## 8. Khuyến nghị

Với tài liệu SDK tương tự, tôi sẽ dùng Flat làm mặc định vì đạt 84% với chi phí truy vấn thấp nhất trong các hệ được đo. Tôi sẽ thử Agentic ở câu hỏi đòi nhiều bằng chứng hoặc dễ suy diễn, dựa trên kết quả q07 và q25, rồi kiểm tra lại mức tăng 8 điểm phần trăm trên tập lớn hơn. Wiki phù hợp để rà soát mâu thuẫn như q11. Graph đáng giữ cho các tác vụ cần truy vết quan hệ và bằng chứng, còn điểm truy vấn graph/hybrid ở nhóm câu khó chưa vượt Flat trong lần đo này.
