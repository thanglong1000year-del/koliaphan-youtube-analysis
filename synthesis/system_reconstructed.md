# Pha 6 — Dựng lại hệ thống phương pháp của kênh

Tài liệu này mô tả **hệ thống như kênh trình bày**, chưa phán xét. Phần phản biện nằm ở
`adversarial_review.md`. Mọi mục đều kèm `[video_id @ mm:ss]`; mức A/B/C là mức bằng chứng
(A = quy tắc cụ thể lặp lại nhiều video, B = giải thích khái niệm, C = quan điểm/dự báo).

## 1. Giả thiết nền

Toàn bộ hệ thống đứng trên một mệnh đề duy nhất: **sức mua của tiền giảm dần theo thời
gian, nên tài sản tính bằng tiền có xu hướng tăng về danh nghĩa**. Từ đó mọi câu hỏi "có
nên mua không" được chuyển thành "mua lớp tài sản nào và vào lúc nào".

Bậc thang tài sản theo thứ tự kênh đề xuất [tBd3go8dY_0 @ 38:12, mức A]:

1. Gửi tiết kiệm — bậc thấp nhất, chỉ giữ tiền khỏi mất giá một phần
2. Vàng
3. Bất động sản **gắn với đất** (phân biệt rõ với chung cư, vì chung cư thiếu tính hiếm)
4. Cổ phiếu — coi là công cụ tốt nhất để khai thác xu thế tài sản tăng, và là thứ "ai cũng
   đầu tư được" [tBd3go8dY_0 @ 39:24, mức A]

## 2. Tầng một — đọc vĩ mô trước khi nhìn đồ thị

Kênh phát biểu thẳng rằng **phân tích vĩ mô mạnh hơn phân tích kỹ thuật**, vì chỉ số và tin
vĩ mô ra trước tín hiệu kỹ thuật [DyBOL2e0Bw0 @ 08:23, mức A].

Chuỗi truyền dẫn được dùng đi dùng lại:

> lãi suất Mỹ và Việt Nam thấp → dòng tiền rẻ → thị trường Việt Nam đi lên
> [DyBOL2e0Bw0 @ 08:23, mức A]

Các đầu vào vĩ mô kênh theo dõi hằng tuần: quyết định và biên bản họp Fed
[SuEniOLvciI @ 01:11, mức B], CPI và kỳ vọng lạm phát [YyeofhNjLAU @ 00:00, mức B], bảng
lương Mỹ [gZU6tLLI2FU @ 04:49, mức C], lợi suất trái phiếu kho bạc Mỹ, tỷ giá đô la, và
riêng với Việt Nam là giải ngân đầu tư công [VX0H1mpdE5c @ 03:33, mức B].

Một nguyên tắc hành vi quan trọng ở tầng này: **tin xấu đã được biết trước thì không còn là
tin xấu**. Khi Fed nâng lãi suất, thị trường chỉnh ngắn hạn rồi dòng tiền lớn quay lại, vì
"mọi thứ đã thể hiện vào giá" [y47EV5f1gSE @ 07:10, mức A]. Trước mỗi phiên công bố lãi
suất, kênh khuyên giao dịch ít, "đi nhẹ nói khẽ", chờ kết quả [y47EV5f1gSE @ 00:00, mức A].

## 3. Tầng hai — vàng là lớp tài sản trung tâm

Vàng xuất hiện ở 1.702 topic unit, nhiều gấp rưỡi chủ đề đứng thứ hai. Luận điểm được dựng
theo ba lớp:

**Lớp lịch sử - chính trị.** Thế giới neo vào đô la, đô la từng neo vào vàng rồi bỏ neo
[PY2JIPkdwrE @ 03:37, mức B]. Quyền lực đồng đô la đứng trên ba trụ: dầu mỏ, trái phiếu
chính phủ Mỹ, và hệ thống tài chính phương Tây [VN0wisIHoOs @ 00:00, mức A].

**Lớp dòng tiền.** Sau khi dự trữ của Nga bị tịch thu, ngân hàng trung ương các nước bán đô
mua vàng [iG3qhwENmrw @ 05:53, mức A]; vàng đã chiếm hơn 20% cơ cấu dự trữ, mức cao nhất kể
từ 1990 [BMln3QfjX5k @ 08:24, mức A]. Cộng thêm dòng tiền từ các quỹ ETF vàng.

**Lớp định giá.** Chi phí sản xuất một ounce vàng được dùng như sàn mềm của giá
[ZtX93u3RI3k @ 08:24, mức A]. Cùng mạch này là quan sát **sóng vàng chạy trước, sóng cổ
phiếu khai thác vàng chạy sau** [ZtX93u3RI3k @ 08:24, mức A].

Cơ học giao dịch vàng tài khoản được dạy khá cụ thể: 1 lot = 100 ounce, 0,01 lot = 1 ounce,
phí khoảng 20 cent cho 0,01 lot [1roEnhMUyz8 @ 11:55, mức A].

## 4. Tầng ba — khung kỹ thuật thật sự: bộ đường trung bình động

Kênh gần như không dùng công cụ SMC/ICT. Chữ ký kỹ thuật của kênh là một bộ đường trung bình
động cố định, dùng chung cho vàng, cổ phiếu và chỉ số:

| Đường | Vai trò trong hệ thống | Nguồn |
|---|---|---|
| MA 10 tuần | Xu thế trung hạn; cắt xuống gọi là "lát cắt tử thần" → thoát để quản trị rủi ro | yhxNymClkbk @ 02:25 (A) |
| MA 20 tuần | Mốc xu thế; thủng xuống là tín hiệu thoát | yhxNymClkbk @ 02:25 (A) |
| MA 20 ngày | Mốc điều chỉnh bình thường trong xu thế tăng | 7CY_u78YVFs @ 02:23 (B) |
| MA 50 ngày | Kháng cự/hỗ trợ động ngắn hạn | Lp_NmwWzpWs @ 03:35 (A) |
| MA 200 ngày | Vùng mua dài hạn hấp dẫn; mốc trung bình giá khi giải ngân | LSwZLrBB36U @ 02:23, 4Wgv4H7kT1g @ 08:23 (A) |

Ghép với đó là **quy tắc đọc ngưỡng theo thứ tự**, quy tắc kỹ thuật được phát biểu rõ ràng
nhất trong toàn kênh:

> Vượt kháng cự 1 thì hướng tới kháng cự 2. Thủng hỗ trợ 1 thì hướng tới hỗ trợ 2. Lên
> kháng cự 2 không qua được thì quay lại dò đáy. [wdpenmxjQxQ @ 02:23, mức A]

Kèm nguyên tắc đảo vai trò: kháng cự bị vượt qua trở thành hỗ trợ, minh hoạ bằng giai đoạn
2016 và nhịp Covid [57YGeGHTFc0 @ 41:59, mức A]. Ba loại ngưỡng được dùng song song: đỉnh
đáy cũ, số tròn (ví dụ 1.800), và chính các đường MA [Lp_NmwWzpWs @ 03:35, mức A].

## 5. Tầng bốn — vào lệnh, giữ lệnh, thoát lệnh

**Vào lệnh.** Chờ tín hiệu xác nhận, không vào ngay khi cấu trúc gần và cấu trúc xa mâu
thuẫn nhau [fORoiADQ1II @ 21:30, mức A]. Giải ngân từng phần, chậm, không mua đuổi
[zgzehy1nNQM @ 03:32, mức A]; thực tế quỹ của kênh giải ngân hai bậc 50% rồi 100%, trung
bình giá quanh MA 200 ngày [LSwZLrBB36U @ 02:23, mức B].

**Giữ lệnh.** Stop loss đặt dưới vùng kỹ thuật, có ví dụ số cụ thể trên thị trường vàng
[1roEnhMUyz8 @ 25:02, mức A]. Hai cách chốt lời: đặt đích sẵn, hoặc **nâng dần stop loss**
để giữ trọn con sóng [fORoiADQ1II @ 25:05, mức A] — đây chính là trailing stop về bản chất,
dù kênh không dùng thuật ngữ đó. Chốt lời từng phần TP1 khoảng 30%, và muốn làm được thì
phải tách thành nhiều lệnh nhỏ ngay từ đầu [1roEnhMUyz8 @ 26:13, mức A].

**Thoát lệnh.** Kênh phân biệt rành mạch hai lý do bán: *chốt lời* sau nhịp tăng, và *quản
trị rủi ro* khi cấu trúc gãy — thủng MA 20 tuần cộng MA 10 tuần cắt xuống thì thoát ngay,
"chứ không phải chốt lời" [yhxNymClkbk @ 02:25, mức A].

## 6. Tầng năm — hai chế độ hành xử: tích sản và lướt sóng

Đây là phân đôi quan trọng nhất về mặt hành vi, và kênh giữ nó khá nhất quán.

**Tích sản**: mua dần ở vùng thấp, giữ nhiều năm. "Tích sản là phải mua lúc thấp", dẫn kèm
nguyên tắc Buffett tham lam khi người khác sợ hãi [fnjvATedwYU @ 04:48, mức A]. Trong nhịp
giảm hoảng loạn, người tích sản vàng vật chất được khuyên mua dần, và kênh nói rõ phần này
"không nói gì cho những người đầu cơ lướt sóng vàng vật chất" [Dk0CLZXlVhw @ 03:35, mức A].
Điều kiện tiên quyết là **có sẵn tiền mặt và kế hoạch trước khi khủng hoảng xảy ra**
[425Vrxe4-hc @ 04:50, mức A].

**Lướt sóng**: dùng bộ MA và ngưỡng theo thứ tự, có stop loss, chốt từng phần.

Phân bổ danh mục, các con số cụ thể hiếm hoi: Ray Dalio khuyến nghị khoảng 10% danh mục vào
vàng, và kênh lập luận rằng nhà đầu tư cá nhân có thể cần tỷ trọng cao hơn nhiều, khoảng
30-35% [iG3qhwENmrw @ 02:20, mức C — là diễn giải của kênh, không phải khuyến nghị của
Dalio]. Với cổ phiếu, kênh tán thành kiểu danh mục vài mã đầu ngành, chỉ gom thêm khi thị
trường đỏ, giữ 3-5 năm [cRcmOl43kXI @ 07:11, mức B].

## 7. Ba trụ cột để tồn tại

Khung tổng kết mà kênh dùng để trả lời vì sao phần lớn nhà đầu tư nhỏ lẻ thua lỗ
[LSwZLrBB36U @ 05:57, mức A]:

1. Kiến thức
2. Quản trị rủi ro
3. Quản trị cảm xúc

Thiếu cả ba thì chắc chắn mất tiền; thiếu một hoặc hai thì "cũng dần dần" mất. Mô-típ hỏng
việc điển hình được mô tả là **mua đỉnh, bán đáy**: hưng phấn mua khi giá đã cao, hoang mang
bán khi giá về đáy [LSwZLrBB36U @ 05:57, mức A]. Thang đo hoảng loạn được kênh dùng là chỉ
số VIX: vùng 30-40 là hoảng loạn, 40-60 là khủng hoảng [bJ82fJ0kl54 @ 05:59, mức A].

## 8. Sơ đồ tổng thể

```
Giả thiết: tiền mất giá
        ↓
Bậc thang tài sản: tiết kiệm < vàng < đất < cổ phiếu
        ↓
Tầng vĩ mô: Fed, lãi suất, lạm phát, tỷ giá, đầu tư công
        ↓  (lọc bối cảnh: thuận hay nghịch)
Tầng thị trường: vàng / chứng khoán VN / crypto
        ↓  (chọn lớp tài sản đang được dòng tiền hướng tới)
Tầng kỹ thuật: bộ MA 10-20 tuần, 20-50-200 ngày + ngưỡng theo thứ tự
        ↓  (định vùng mua, vùng thoát)
Tầng thực thi: chờ xác nhận → giải ngân từng phần → stop loss → nâng stop → chốt từng phần
        ↓
Chế độ hành xử: tích sản (giữ nhiều năm) hoặc lướt sóng (theo cấu trúc)
        ↓
Ba trụ cột: kiến thức + quản trị rủi ro + quản trị cảm xúc
```
