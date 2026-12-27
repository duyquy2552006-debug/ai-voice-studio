/* MotionLib — danh mục kho đồ họa: tên tiếng Việt, từ khóa, và thẻ {tên} trong kịch bản. Hàm thuần, không vẽ.
   {tiền} đứng trước từ nào thì hình hiện khi đọc tới từ đó; {tiền +0,3} = trễ thêm 0,3 giây. Nét vẽ ở mo_icons.js, hàm vẽ ở mo_pics.js. */
(function (global) {
  "use strict";

  const Core = global.MotionCore;

  // Mỗi dòng: tên | nét trong mo_icons.js | chuyển động (mo_pics.js) | hình màu (emoji có sẵn của Windows, dùng ở kiểu hình mới; "-" = không có, vẽ nét) | từ khóa để máy tự ghép (cũng dùng làm tên gọi khác)
  const PICS = {
    "Con người": `
người | user | nay | 🧑 | một người, cá nhân
nhóm người | users | nay | 👥 | mọi người, cộng đồng, khách hàng, đám đông, đồng nghiệp, bạn bè
não | brain | dap | 🧠 | bộ não, trí nhớ, trí não, suy nghĩ, ghi nhớ, tâm lý, thần kinh
trái tim | heart | dap | ❤️ | tim, tình yêu, yêu thương, sức khỏe, tim mạch
mắt | eye | nay | 👀 | đôi mắt, thị giác, quan sát
tai | ear | lac | 👂 | thính giác, lắng nghe
bàn tay | hand | lac | ✋ | giơ tay
bắt tay | handshake | nay | 🤝 | hợp tác, thỏa thuận, đối tác
em bé | baby | lac | 👶 | trẻ em, trẻ nhỏ, đứa trẻ
mặt cười | smile | nay | 😊 | vui vẻ, hạnh phúc, hài lòng
mặt buồn | frown | lac | 😞 | buồn bã, thất vọng, chán nản, căng thẳng
xương | bone | lac | 🦴 | bộ xương, xương khớp
tập luyện | dumbbell | nay | 🏋️ | tập thể dục, cơ bắp, rèn luyện, tập gym`,
    "Học tập": `
sách | book-open | nay | 📖 | quyển sách, cuốn sách, đọc sách, trang sách
bút | pencil | lac | ✏️ | cây bút, viết ra, ghi chép, bài viết
học vị | graduation-cap | nay | 🎓 | tốt nghiệp, sinh viên, học sinh, đại học, kiến thức
bóng đèn | lightbulb | sang | 💡 | đèn, ý tưởng, sáng tạo, mẹo, bí quyết
kính hiển vi | microscope | nay | 🔬 | nghiên cứu, vi khuẩn, tế bào, phòng thí nghiệm
bình thí nghiệm | flask-conical | lac | 🧪 | thí nghiệm, hóa học, hóa chất
nguyên tử | atom | xoay | ⚛️ | vật lý, phân tử, khoa học
dna | dna | nay | 🧬 | gen, di truyền, adn
trường học | school | nay | 🏫 | nhà trường, lớp học
thước | ruler | lac | 📏 | đo lường, kích thước
máy tính bỏ túi | calculator | nay | 🧮 | tính toán, phép tính, toán học
mảnh ghép | puzzle | lac | 🧩 | ghép lại, giải pháp`,
    "Tiền bạc": `
tiền | circle-dollar-sign | lat | 💰 | đồng tiền, tiền bạc, thu nhập, lương, chi phí, giá cả, lợi nhuận
đồng xu | coins | nay | 🪙 | tiền lẻ, lãi suất, lãi kép
heo đất | piggy-bank | nay | 🐷 | tiết kiệm, để dành
ví tiền | wallet | nay | 👛 | ví, cái ví, chi tiêu
thẻ ngân hàng | credit-card | lat | 💳 | thẻ tín dụng, thanh toán
giỏ hàng | shopping-cart | nay | 🛒 | mua sắm, mua hàng, siêu thị
món quà | gift | rung | 🎁 | quà, quà tặng, phần thưởng, miễn phí
ngân hàng | landmark | nay | 🏦 | chính phủ, nhà nước, luật pháp
tăng | trending-up | nay | 📈 | tăng trưởng, tăng lên, phát triển, tiến bộ
giảm | trending-down | nay | 📉 | giảm xuống, sụt giảm, suy giảm, thua lỗ
tỉ lệ | chart-pie | nay | 📊 | phần trăm, tỷ lệ, thị phần
công việc | briefcase | nay | 💼 | đi làm, doanh nghiệp, công ty, kinh doanh`,
    "Công nghệ": `
điện thoại | smartphone | rung | 📱 | mạng xã hội, ứng dụng, lướt mạng
máy tính | laptop | nay | 💻 | phần mềm, lập trình, máy vi tính
rô bốt | bot | nay | 🤖 | trí tuệ nhân tạo, robot, người máy, tự động hóa
con chip | cpu | nay | - | vi xử lý, bộ xử lý
wifi | wifi | nay | 📶 | mạng không dây, internet, kết nối mạng
dữ liệu | database | nay | 🗄️ | cơ sở dữ liệu, máy chủ, lưu trữ
đám mây | cloud | bay | ☁️ | bầu trời
ổ khóa | lock | lac | 🔒 | khóa, mật khẩu, bảo mật, khóa lại
chìa khóa | key-round | lac | 🔑 | mấu chốt, then chốt
lá chắn | shield-check | nay | 🛡️ | bảo vệ, an toàn, miễn dịch
bánh răng | settings | xoay | ⚙️ | cơ chế, vận hành, cài đặt, động cơ
pin | battery-charging | nay | 🔋 | năng lượng, sạc pin
máy ảnh | camera | nay | 📷 | chụp ảnh, bức ảnh, nhiếp ảnh
quay phim | video | nay | 🎬 | video, bộ phim, thước phim
micro | mic | nay | 🎤 | thu âm, giọng nói, phát biểu
tai nghe | headphones | lac | 🎧 | nghe nhạc, podcast
âm nhạc | music | lac | 🎵 | bài hát, nốt nhạc, giai điệu
trò chơi | gamepad-2 | lac | 🎮 | chơi game, giải trí
thư | mail | nay | ✉️ | email, bức thư, thư điện tử
tin nhắn | message-circle | nay | 💬 | nhắn tin, trò chuyện, bình luận, giao tiếp
chuông | bell | lac | 🔔 | thông báo, nhắc nhở
nam châm | magnet | lac | 🧲 | thu hút, từ trường, hấp dẫn`,
    "Thời gian": `
đồng hồ | clock | nay | 🕒 | thời gian, mỗi giờ, hàng giờ, đúng giờ, giờ đồng hồ
đồng hồ cát | hourglass | lac | ⏳ | chờ đợi, sắp hết giờ, kiên nhẫn
lịch | calendar-days | nay | 📅 | mỗi ngày, hàng ngày, kế hoạch, lịch trình, thói quen
báo thức | alarm-clock | rung | ⏰ | thức dậy, buổi sáng, dậy sớm
lặp lại | refresh-cw | xoay | 🔄 | tuần hoàn, ôn lại, chu kỳ, quay lại`,
    "Thiên nhiên": `
cây | tree-pine | lac | 🌲 | cây cối, khu rừng, cái cây, trồng cây
mầm cây | sprout | nay | 🌱 | nảy mầm, hạt giống, lớn lên, bắt đầu nhỏ
chiếc lá | leaf | lac | 🍃 | lá, môi trường, lá cây, thực vật
bông hoa | flower-2 | lac | 🌸 | hoa, hoa nở, mùa xuân
mặt trời | sun | xoay | ☀️ | ánh nắng, trời nắng, ban ngày, mùa hè
mặt trăng | moon | lac | 🌙 | trăng, ban đêm, giấc ngủ, buổi tối, trước khi ngủ
mưa | cloud-rain | bay | 🌧️ | trời mưa, cơn mưa, bão
tia sét | zap | rung | ⚡ | điện, sấm sét, nhanh như chớp, tốc độ
ngọn lửa | flame | dap | 🔥 | lửa, đốt cháy, nhiệt độ, đam mê, động lực
giọt nước | droplet | nay | 💧 | nước, uống nước, chất lỏng
núi | mountain | nay | ⛰️ | ngọn núi, đỉnh cao, thử thách
trái đất | earth | nay | 🌏 | thế giới, hành tinh, toàn cầu, quả đất
gió | wind | bay | 💨 | cơn gió, không khí, hít thở
bông tuyết | snowflake | xoay | ❄️ | mùa đông, lạnh giá, đóng băng
cá | fish | bay | 🐟 | con cá, đại dương
chó | dog | nay | 🐶 | con chó
mèo | cat | nay | 🐱 | con mèo
chim | bird | bay | 🐦 | con chim, tự do
con bọ | bug | rung | 🐞 | côn trùng, lỗi phần mềm, virus`,
    "Đồ vật, nơi chốn": `
nhà | house | nay | 🏠 | ngôi nhà, căn nhà, gia đình, ở nhà
tòa nhà | building-2 | nay | 🏢 | thành phố, văn phòng, đô thị
nhà máy | factory | nay | 🏭 | sản xuất, công nghiệp, ô nhiễm
xe hơi | car | bay | 🚗 | xe, ô tô, lái xe, giao thông
xe đạp | bike | bay | 🚲 | đạp xe
máy bay | plane | bay | ✈️ | du lịch, chuyến bay, sân bay
tên lửa | rocket | bay | 🚀 | tàu vũ trụ, bứt phá, khởi nghiệp, tăng tốc
con tàu | ship | bay | 🚢 | tàu thủy, vận chuyển, xuất khẩu
tàu hỏa | train-front | rung | 🚆 | xe lửa, đường sắt
cà phê | coffee | nay | ☕ | tách cà phê, caffeine, uống trà
bữa ăn | utensils | nay | 🍽️ | ăn uống, đồ ăn, thức ăn, món ăn, bữa cơm
quả táo | apple | lac | 🍎 | trái cây, hoa quả, dinh dưỡng, ăn kiêng
viên thuốc | pill | lac | 💊 | thuốc, uống thuốc, thuốc men, liều thuốc, vitamin
bệnh viện | hospital | nay | 🏥 | bác sĩ, khám bệnh, bệnh nhân, y tế
giường | bed | nay | 🛏️ | đi ngủ, ngủ đủ, ngủ ngon
búa | hammer | lac | 🔨 | xây dựng, sửa chữa, công cụ
hộp hàng | package | nay | 📦 | gói hàng, sản phẩm, giao hàng
thùng rác | trash-2 | rung | 🗑️ | vứt bỏ, rác thải, xóa bỏ
kính lúp | search | bay | 🔍 | tìm kiếm, tìm hiểu, tra cứu, khám phá
bản đồ | map | nay | 🗺️ | lộ trình, lãnh thổ
địa điểm | map-pin | nay | 📍 | vị trí, điểm đến
la bàn | compass | lac | 🧭 | định hướng, phương hướng`,
    "Ký hiệu": `
đúng | circle-check | nay | ✅ | chính xác, hoàn thành, thành công
sai | circle-x | rung | ❌ | sai lầm, thất bại, không nên, đừng bao giờ
cảnh báo | triangle-alert | rung | ⚠️ | nguy hiểm, cẩn thận, chú ý, rủi ro
câu hỏi | circle-question-mark | lac | ❓ | vì sao, tại sao, thắc mắc, dấu hỏi
mục tiêu | target | dap | 🎯 | mục đích, tập trung, trọng tâm
cúp | trophy | nay | 🏆 | chiến thắng, vô địch, giải thưởng
huy chương | medal | lac | 🏅 | thành tích
ngôi sao | star | sang | ⭐ | sao, nổi bật, đánh giá, xuất sắc
lấp lánh | sparkles | sang | ✨ | kỳ diệu, phép màu, đặc biệt
vương miện | crown | nay | 👑 | nhà vua, vua chúa, hoàng đế
lá cờ | flag | lac | 🚩 | cờ, quốc gia, đất nước, cột mốc
cái cân | scale | lac | ⚖️ | cân, cân bằng, so sánh, công bằng, cân nhắc
mắt xích | link | lac | 🔗 | liên kết, mối liên hệ, gắn kết`
  };

  // Hiệu ứng nhấn vào chữ/hình của nhịp đang đọc.
  const EFFECTS = [
    { id: "khoanh", name: "khoanh tròn", also: ["khoanh"], note: "vẽ vòng tròn quanh nội dung đang đọc" },
    { id: "chan", name: "gạch chân", also: ["gạch dưới"], note: "kẻ 2 nét phấn bên dưới" },
    { id: "bo", name: "gạch bỏ", also: ["gạch ngang", "xóa"], note: "gạch chéo điều sai, điều nên bỏ" },
    { id: "ten", name: "mũi tên", also: ["chỉ vào"], note: "mũi tên chỉ vào nội dung" },
    { id: "to", name: "phóng to", also: ["zoom"], note: "máy quay tiến sát vào nội dung" },
    { id: "tia", name: "tia sáng", also: ["nhấn mạnh"], note: "tia nét bung quanh nội dung" }
  ];

  const norm = (s) => String(s || "").normalize("NFC").toLowerCase().replace(/\s+/g, " ").trim();
  const GROUPS = Object.entries(PICS).map(([label, rows]) => ({
    label,
    pics: rows.trim().split("\n").map((row) => {
      const [name, icon, move, emo, words] = row.split("|").map((s) => s.trim());
      return { name, icon, move, emo: emo === "-" ? "" : emo, words: words ? words.split(",").map(norm) : [] };
    })
  }));
  const BY_ICON = Object.create(null), EXACT = Object.create(null), LOOSE = Object.create(null);   // không có sẵn 'constructor'…
  const learn = (key, it) => {
    if (!EXACT[key]) EXACT[key] = it;
    const bare = Core.stripMarks(key);
    if (!LOOSE[bare]) LOOSE[bare] = it;
  };
  const ALL = GROUPS.flatMap((g) => g.pics);
  ALL.forEach((p) => { BY_ICON[p.icon] = p; });
  EFFECTS.forEach((e) => [e.name, ...e.also].forEach((s) => learn(norm(s), { fx: e.id })));
  ALL.forEach((p) => learn(norm(p.name), { pic: p.icon }));
  ALL.forEach((p) => p.words.forEach((w) => learn(w, { pic: p.icon })));

  // Tên trong thẻ → {pic} | {fx} | null. Gõ không dấu vẫn nhận, nhưng gõ có dấu thì theo đúng dấu trước.
  function find(name) {
    const key = norm(name);
    return EXACT[key] || LOOSE[Core.stripMarks(key)] || null;
  }

  function nameOf(it) { return it.pic ? BY_ICON[it.pic].name : EFFECTS.find((e) => e.id === it.fx).name; }

  // ---------- thẻ {tên} ----------
  const tagRe = () => /\{\s*([^{}|]{1,40}?)\s*([+-]\s*\d+(?:[.,]\d+)?)?\s*\}/g;
  const wordsIn = (s) => Core.spokenText({ text: s }).split(/\s+/).filter(Boolean).length;
  const delayOf = (raw) => (raw ? Math.max(-9, Math.min(9, Number(raw.replace(/\s/g, "").replace(",", ".")))) : 0);

  /* Bóc thẻ khỏi 1 đoạn chữ → {text: chữ sạch, tags: [{pic|fx, at: hiện lúc đọc từ thứ mấy, delay}], unknown: [tên lạ]}.
     Tên lạ thì để nguyên chữ (có thể người viết thật sự muốn dấu ngoặc nhọn). */
  function extract(raw) {
    const src = String(raw || ""), tags = [], unknown = [];
    let text = "", last = 0;
    for (const m of src.matchAll(tagRe())) {
      const it = find(m[1]);
      text += src.slice(last, m.index);
      last = m.index + m[0].length;
      if (!it) { unknown.push(m[1]); text += m[0]; continue; }
      const glued = /\S$/.test(text), next = src.slice(last);   // "tiền{tiền}," → tính là từ vừa đọc
      tags.push({ ...it, at: Math.max(0, wordsIn(text) - (glued ? 1 : 0)), delay: delayOf(m[2]) });
      if (/^\s*([.,;:!?…)]|$)/.test(next)) { text = text.trimEnd(); last += /^\s*/.exec(next)[0].length; }
      else if (!text || /\s$/.test(text)) last += /^\s*/.exec(next)[0].length;
    }
    text += src.slice(last);
    return tags.length ? { text: text.trim(), tags, unknown } : { text: src, tags, unknown };
  }

  // Nhịp có chỗ đặt hình ngay cạnh chữ; loại khác thì hình hiện ở khung bên cạnh.
  const inline = (kind) => Core.SCENE_TYPES.some((t) => t.item === kind);   // loại nhịp nhận {hình} ngay trên mục
  // Trường không phải chữ để đọc.
  const RAW = ["kind", "text", "say", "code", "file", "pic"];

  // Chạy sau khi đọc xong kịch bản: bóc thẻ khỏi mọi chữ, ghi beat.pic (hình cạnh chữ) và beat.cues (hiện theo lời).
  function decorate(doc) {
    let n = 0;   // thứ tự thẻ trong kịch bản, để kéo trên dòng thời gian thì sửa đúng thẻ (retag)
    doc.title = extract(doc.title).text;
    doc.scenes.forEach((sc) => {
      sc.title = extract(sc.title).text;
      sc.beats.forEach((b) => {
        if (b.kind === "code") { b.text = String(b.text); }
        const shown = b.kind === "code" ? { text: b.text, tags: [], unknown: [] } : extract(b.text), said = extract(b.say);
        const cues = [];
        for (const tag of shown.tags) {
          tag.n = n++;
          if (tag.pic && !b.pic && inline(b.kind)) b.pic = tag.pic;
          else cues.push({ ...tag, at: said.text ? 0 : tag.at });
        }
        for (const tag of said.tags) cues.push({ ...tag, n: n++, drag: !b.led });   // lời dẫn đứng trước mục trong kịch bản: thứ tự thẻ khác, không kéo
        if (shown.tags.length) {
          b.text = shown.text;
          Object.keys(b).forEach((k) => { if (typeof b[k] === "string" && !RAW.includes(k)) b[k] = extract(b[k]).text; });
          if ("num" in b) Object.assign(b, Core.parseStatValue(b.value));
        }
        b.say = said.text;
        // Dòng chỉ có mỗi hình: phải có gì đó để đọc, không thì lúc thu nhịp này trống và các nhịp sau lệch.
        if (!b.text && !b.say && shown.tags.length) b.text = nameOf(shown.tags[0]);
        if (cues.length) b.cues = cues;
        for (const name of [...shown.unknown, ...said.unknown]) {
          doc.warnings.push({ line: b.line, msg: "Kho đồ họa chưa có «" + name + "», đang coi là chữ thường. Mở «🎨 Kho đồ họa» để chọn." });
        }
      });
    });
  }
  Core.onParsed(decorate);

  // ---------- sửa kịch bản ----------
  // Gọi fn(thẻ, thứ tự) cho từng thẻ hiểu được, bỏ qua khối ``` code ```; fn trả chữ thay thế. Thứ tự trùng với decorate.
  function mapTags(script, fn) {
    let n = 0, open = false;
    return script.split("\n").map((line) => {
      const next = Core.fenceStep(open, line);
      if (next !== open) { open = next; return line; }
      const own = /^\s*\[([^\]]+)\][^|]*/.exec(line), skip = own && (Core.SCENE_TYPES.find((t) => t.tag === Core.stripMarks(own[1]).trim()) || {}).tagHead === "pic" ? own[0].length : 0;   // "[hình] {não}": tên cảnh, không phải thẻ
      return open ? line : line.replace(tagRe(), (all, name, delay, at) => (at >= skip && find(name) ? fn({ all, name, delay: delayOf(delay) }, n++) : all));
    }).join("\n");
  }

  // Đổi độ trễ của thẻ thứ n (phải đúng là hình/hiệu ứng it) → kịch bản mới, không khớp thì null.
  function retag(script, n, it, delay) {
    let ok = false;
    const d = Math.round(Math.max(-9, Math.min(9, delay)) * 10) / 10;
    const out = mapTags(script, (tag, k) => {
      const got = find(tag.name);
      if (k !== n || got.pic !== it.pic || got.fx !== it.fx) return tag.all;
      ok = true;
      return "{" + tag.name + (d ? " " + (d > 0 ? "+" : "-") + String(Math.abs(d)).replace(".", ",") : "") + "}";
    });
    return ok ? out : null;
  }

  // Từ khóa dài xét trước: "đồng hồ cát" không bị "đồng hồ" giành mất.
  const KEYS = ALL.flatMap((p) => [norm(p.name), ...p.words].map((w) => [w, p])).sort((a, b) => b[0].length - a[0].length);
  // Từ quá chung hoặc hay nằm trong từ khác nghĩa: chỉ dùng làm tên thẻ, không tự ghép.
  const VAGUE = new Set(["người", "đúng", "sai", "tăng", "giảm", "thư", "lịch", "pin", "cá", "gen", "điện", "nhà", "cây", "mưa", "gió", "núi", "tai", "cúp", "giường", "thước", "video", "nước", "bão",
    "sao", "đèn", "quà", "ví", "khóa", "lá", "hoa", "thuốc", "cờ", "cân", "xe"]);
  const OTHER = /^(tiền (đề|sử|lệ|tuyến|bối|nhiệm|thân|đạo|tố)|mắt cá)(?![\p{L}\p{M}])/u;   // cùng chữ, khác nghĩa
  const isLetter = (ch) => !!ch && /[\p{L}\p{M}\p{N}]/u.test(ch);

  // Từ khóa đầu tiên có trong câu → {pic, at: vị trí chữ} hoặc null. skip: hình đã dùng.
  function spot(text, skip) {
    const s = text.toLowerCase();
    for (const [w, p] of KEYS) {
      if (VAGUE.has(w) || skip.has(p.icon)) continue;
      for (let i = s.indexOf(w); i >= 0; i = s.indexOf(w, i + 1)) {
        if (!isLetter(s[i - 1]) && !isLetter(s[i + w.length]) && !OTHER.test(s.slice(i))) return { pic: p, at: i };
      }
    }
    return null;
  }

  /* Máy tự ghép hình theo từ khóa → {text, added}. Cảnh đã có thẻ thì để yên (người viết tự chọn rồi).
     Chỗ nào chữ có chỗ đặt hình thì ghép vào chữ; không thì ghép vào lời đọc. Mỗi hình 1 lần/cảnh. */
  function autoPlace(script) {
    const lines = script.normalize("NFC").split("\n"), doc = Core.parseScript(lines.join("\n"));
    let added = 0;
    doc.scenes.forEach((sc, i) => {
      const from = sc.line - 1, to = i + 1 < doc.scenes.length ? doc.scenes[i + 1].line - 1 : lines.length;
      if (!Core.typeOf(sc.type).autoPics || lines.slice(from, to).some((s) => s.search(tagRe()) >= 0)) return;
      const used = new Set(), shown = new Set(sc.beats.filter((b) => b.kind !== "kinetic" || b.say).map((b) => b.line - 1));   // chữ chốt không có lời riêng: thẻ nằm ngay trong chữ
      const put = (s, at, name) => { added++; return s.slice(0, at) + "{" + name + "} " + s.slice(at); };
      const label = (s) => { const f = spot(s, used); if (!f) return s; used.add(f.pic.icon); return put(s, /^\s*/.exec(s)[0].length, f.pic.name); };
      for (const k of new Set(sc.beats.filter((b) => inline(b.kind)).map((b) => b.line - 1))) {
        const m = /^(\s*(?:\[[^\]]+\]|[-*•])\s*)(.*)$/.exec(lines[k]);
        if (m) lines[k] = m[1] + (m[1].trim()[0] === "[" ? m[2].split(/(->|=>|→)/).map((s) => (/^(->|=>|→)$/.test(s) ? s : label(s))).join("") : label(m[2]));
      }
      if (used.size) return;
      for (let k = from, open = false; k < to; k++) {
        if (/^\s*```/.test(lines[k])) open = !open;
        if (open || shown.has(k) || !lines[k].trim() || /^\s*(```|\[[^\]]+\])/.test(lines[k])) continue;
        const f = spot(lines[k], used);
        if (f) { used.add(f.pic.icon); lines[k] = put(lines[k], f.at, f.pic.name); }
      }
    });
    return { text: lines.join("\n"), added };
  }

  // Phần kho trong prompt nhờ AI viết kịch bản.
  function promptRules() {
    return [
      "KHO ĐỒ HỌA (dùng thẻ {tên}, chỉ dùng đúng các tên dưới đây):",
      "- Đặt {tên} ngay trước một từ trong lời đọc: đọc tới từ đó thì hình hiện ra. Đặt ở đầu dòng '- ' hoặc đầu một mục của sơ đồ: hình đứng cạnh chữ.",
      "- Mỗi cảnh 1 đến 3 hình, chỉ dùng khi hình đúng nghĩa; thẻ không được đọc thành lời.",
      ...GROUPS.map((g) => "- " + g.label + ": " + g.pics.map((p) => p.name).join(", ") + "."),
      "- Hiệu ứng nhấn vào nội dung đang đọc, tối đa 1 lần mỗi cảnh: " + EFFECTS.map((e) => "{" + e.name + "} " + e.note).join("; ") + "."
    ];
  }

  global.MotionLib = { GROUPS, EFFECTS, BY_ICON, find, extract, retag, autoPlace, promptRules };
})(window);
