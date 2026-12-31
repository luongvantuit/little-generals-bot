const BUTTONS: Record<string, string> = {
  battle: "Bỏ qua trận",
  next: "Ải sau",
  lineup: "Vào trận chiến",
  loss: "Xác nhận thua",
  stage: "Thách",
  done: "Đã vượt ải",
  hero: "Khiêu chiến",
  confirm: "Xác nhận",
  login: "Vào game",
  realm: "Bí Cảnh",
  adventure: "Mạo hiểm",
  city: "Thành",
  entry: "Tứ Hải Phục Ma",
  hero_entry: "Thử Thách Tướng",
}

const ENDINGS: Record<string, string> = {
  finished: "Xong",
  locked: "Ải sau chưa mở",
  lost: "Bị lạc trang",
  limit: "Đủ số trận",
  ready: "Sẵn sàng",
  "time is up": "Hết giờ",
}

const names = (list: string) =>
  list
    .split(", ")
    .map((name) => BUTTONS[name] ?? name)
    .join(", ")

const RULES: [RegExp, (...parts: string[]) => string][] = [
  [/^opening the emulator$/, () => "Đang mở giả lập"],
  [/^opening the game$/, () => "Đang mở game"],
  [/^emulator closed$/, () => "Đã đóng giả lập"],
  [
    /^season started on (\d+)-(\d+)-(\d+), read from the game$/,
    (year, month, day) => `Mùa bắt đầu ${day}/${month}/${year}, đọc từ game`,
  ],
  [
    /^the season countdown was not read.+$/,
    () => "Chưa đọc được đếm ngược mùa, đang dùng ngày tự tính",
  ],
  [/^stopped$/, () => "Đã dừng"],
  [/^logging in$/, () => "Đăng nhập"],
  [/^no chosen chapter opens today$/, () => "Hôm nay không có ải đã chọn"],
  [/^the hero challenge is off$/, () => "Thử Thách Tướng đang tắt"],
  [
    /^not on the login page, restarting the game$/,
    () => "Không ở trang đăng nhập, mở lại game",
  ],
  [
    /^the emulator does not answer, reopening it$/,
    () => "Giả lập không trả lời, đang mở lại",
  ],
  [/^the bot is already running$/, () => "Bot đang chạy rồi"],
  [/^profile (\S+): complete$/, (name) => `Hồ sơ ${name}: đã học đủ`],
  [
    /^profile (\S+): still to learn (.+)$/,
    (name, list) => `Hồ sơ ${name}: còn phải học ${names(list)}`,
  ],
  [/^learn: (\S+) confirmed at .+$/, (name) => `Đã học nút ${names(name)}`],
  [
    /^learn: (\S+) no longer fits.+$/,
    (name) => `Nút ${names(name)} đã đổi, sẽ học lại`,
  ],
  [
    /^([a-z ]+), entering again$/,
    (ended) => `${ENDINGS[ended] ?? ended}, vào lại`,
  ],
  [
    /^([a-z ]+): (\d+) fights, (\d+) losses, (\d+) seconds.*$/,
    (ended, fights, losses, seconds) =>
      `${ENDINGS[ended] ?? ended}: ${fights} trận, thua ${losses}, ${seconds} giây`,
  ],
  [/^engine: (.+)$/, (name) => `Bộ đánh: ${name}`],
  [
    /^the (.+) engine did not start, using the built-in one$/,
    (name) => `Bộ đánh ${name} không chạy được, dùng bộ đánh có sẵn`,
  ],
  [
    /^only (\S+) GB free on the system disk.+$/,
    (free) => `Ổ hệ thống chỉ còn trống ${free} GB, giả lập có thể bị treo`,
  ],
  [
    /^the emulator profile is damaged.+$/,
    () => "Hồ sơ giả lập bị hỏng, bot sẽ học lại",
  ],
  [/^unexpected error$/, () => "Lỗi không lường trước"],
  [
    /^no emulator answers at (\S+?)(?:; .+)?$/,
    (serial) => `Giả lập ở ${serial} không trả lời; hãy mở nó và bật adb`,
  ],
  [
    /^no running emulator with the game was found.+$/,
    () => "Không thấy giả lập nào đang mở có cài game; hãy mở nó và bật adb",
  ],
  [
    /^several emulators have the game; .+?: (.+)$/,
    (list) => `Nhiều giả lập có cài game; hãy chọn một trong Cài đặt: ${list}`,
  ],
  [
    /^several BlueStacks instances; .+?: (.+)$/,
    (list) => `Có nhiều máy ảo BlueStacks; hãy chọn một trong Cài đặt: ${list}`,
  ],
  [/^the game is not installed.+$/, () => "Giả lập này chưa cài game"],
  [/^the game did not open$/, () => "Game không mở được"],
  [
    /^the emulator did not start.+$/,
    () => "Giả lập không mở được, hoặc chưa bật adb",
  ],
  [
    /^no usable screenshot.+$/,
    () => "Không chụp được màn hình game từ giả lập",
  ],
  [
    /^the chosen adb is not at (.+)$/,
    (path) => `Không thấy chương trình adb ở ${path}`,
  ],
  [
    /^adb was not found.+$/,
    () => "Không thấy adb; hãy cài giả lập hoặc chọn adb trong Cài đặt",
  ],
  [
    /^BlueStacks was not found at (.+)$/,
    (path) => `Không thấy BlueStacks ở ${path}`,
  ],
  [
    /^start the emulator by hand.+$/,
    () => "Hãy tự mở giả lập; bot không mở được trên hệ điều hành này",
  ],
  [
    /^move the app to the Applications folder.+$/,
    () => "Hãy kéo app vào thư mục Applications rồi mở từ đó",
  ],
  [
    /^launchd refused the job: (.*)$/s,
    (reason) => `macOS không nhận lịch tự chạy: ${inVietnamese(reason)}`,
  ],
  [
    /^launchd could not run the bot:\s*(.*)$/s,
    (reason) => `macOS không chạy được bot: ${reason}`,
  ],
  [
    /^Task Scheduler refused the job: (.*)$/s,
    (reason) => `Windows không nhận lịch tự chạy: ${reason}`,
  ],
  [
    /^add this with crontab -e:\s*(.+)$/s,
    (lines) => `Hãy thêm dòng này bằng crontab -e: ${lines}`,
  ],
  [
    /^remove the line with crontab -e$/,
    () => "Hãy xóa dòng đó bằng crontab -e",
  ],
  [/^the bot did not stop in time$/, () => "Bot chưa dừng kịp, hãy thử lại"],
  [
    /^stop the bot before moving its data$/,
    () => "Hãy dừng bot trước khi chuyển dữ liệu",
  ],
  [
    /^the data was not moved: (.+)$/s,
    (reason) => `Chưa chuyển được dữ liệu: ${inVietnamese(reason)}`,
  ],
  [
    /^choose a folder outside.+$/,
    () => "hãy chọn thư mục nằm ngoài thư mục dữ liệu hiện tại",
  ],
  [/^(.+) does not exist$/, (path) => `không có thư mục ${path}`],
  [
    /^this copy was not installed; .+$/,
    () => "Bản này không cài qua bộ cài; hãy tự xóa thư mục của nó",
  ],
  [/^failed: (.+)$/s, (reason) => `Lỗi: ${inVietnamese(reason)}`],
]

export function inVietnamese(text: string): string {
  for (const [rule, say] of RULES) {
    const found = rule.exec(text)
    if (found) return say(...found.slice(1))
  }
  return text
}
