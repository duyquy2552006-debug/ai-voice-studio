/* Chạy trong luồng âm thanh: gom tiếng micro thành khúc 2048 mẫu rồi gửi về trang. Giờ tính theo số mẫu nên không lệch. */
class MoRecorder extends AudioWorkletProcessor {
  constructor() {
    super();
    this.buf = new Float32Array(2048);
    this.n = 0;
    this.ended = false;
    // Trang báo dừng: gửi nốt khúc cuối rồi gửi null = "hết". Trang phải chờ null này: lúc máy bận, nhiều khúc còn xếp hàng chưa tới.
    this.port.onmessage = () => {
      this.port.postMessage(this.buf.slice(0, this.n));
      this.port.postMessage(null);
      this.ended = true;
    };
  }

  process(inputs) {
    if (this.ended) return false;
    const ch = inputs[0] && inputs[0][0];
    if (!ch) return true;
    for (let i = 0; i < ch.length; i++) {
      this.buf[this.n++] = ch[i];
      if (this.n === this.buf.length) {
        this.port.postMessage(this.buf);   // postMessage chép mảng, dùng lại buf được
        this.n = 0;
      }
    }
    return true;
  }
}

registerProcessor("mo-recorder", MoRecorder);
