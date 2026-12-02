from datetime import date
from email.parser import BytesParser
from email.policy import default
from html import escape
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlencode, urlsplit
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
UPLOAD_DIR = ROOT / "uploads"
MAX_PHOTO_SIZE = 5 * 1024 * 1024
KATEGORI_LOKASI = {
    "fakultas": "Fakultas / Gedung",
    "area-umum": "Area umum kampus",
    "kantin": "Kantin / Tempat makan",
    "lainnya": "Lokasi lainnya",
}
KONTAK = {
    "rina": {
        "nama": "Rina Putri",
        "produk": "Modul Praktikum Fisika Dasar",
        "harga": "Rp15.000",
        "foto": "assets/modul-fisika.jpeg",
        "kategori": "Buku & Alat Tulis",
        "kondisi": "Bekas Pemakaian Wajar",
        "deskripsi": "Modul Praktikum Fisika Dasar. Dipakai satu semester, halaman lengkap, dengan coretan pensil di halaman 20–25 dan sampul sedikit lecet.",
        "buyer": "Halo Kak, modulnya masih ada? Kalau saya ambil hari ini, boleh Rp10.000?",
        "seller": "Masih ada. Kondisinya sesuai deskripsi. Bisa Rp10.000, ya.",
        "buyer_final": "Boleh, saya setuju Rp10.000. Kita bisa COD di kampus?",
        "seller_final": "Bisa. Silakan tentukan lokasi dan waktunya lewat panel COD di samping.",
    },
    "dimas": {
        "nama": "Dimas Hasibuan",
        "produk": "Lampu Belajar LED Meja",
        "harga": "Rp40.000",
        "foto": "assets/Lampu.jpeg",
        "kategori": "Perlengkapan Kos",
        "kondisi": "Seperti Baru",
        "deskripsi": "Lampu Belajar LED Meja. Kondisi masih bagus dan semua tombol berfungsi.",
        "buyer": "Halo Kak, Lampunya masih ada? Kalau saya ambil hari ini boleh Rp30.000?",
        "seller": "Masih tersedia dan semua tombol berfungsi. Bisa Rp30.000, ya.",
        "buyer_final": "Oke, Rp30.000 cocok. Kita janjian COD di kampus?",
        "seller_final": "Siap. Pilih lokasi dan waktunya lewat panel COD di samping.",
    },
    "aulia": {
        "nama": "Aulia Nasution",
        "produk": "Jas Lab Putih Ukuran L",
        "harga": "Rp35.000",
        "foto": "assets/Jaslab.jpeg",
        "kategori": "Pakaian & Aksesori",
        "kondisi": "Bekas Pemakaian Wajar",
        "deskripsi": "Jas laboratorium putih ukuran L, masih layak pakai dan bersih.",
        "buyer": "Halo Kak, jas labnya masih ada? Bisa kurang jadi Rp30.000?",
        "seller": "Masih ada. Boleh Rp32.000 karena kondisinya masih bagus.",
        "buyer_final": "Setuju Rp32.000. Bisa ketemu di kampus besok?",
        "seller_final": "Bisa. Tentukan lokasi dan waktunya lewat panel COD di samping.",
    },
    "bima": {
        "nama": "Bima Siregar",
        "produk": "Jaket Hoodie Hitam Ukuran L",
        "harga": "Rp75.000",
        "foto": "assets/jaket.jpeg",
        "kategori": "Pakaian & Aksesori",
        "kondisi": "Minus Pemakaian",
        "deskripsi": "Jaket hoodie hitam ukuran L. Ada sedikit tanda pemakaian, silakan cek saat COD.",
        "buyer": "Halo Kak, hoodienya masih ada? Kalau saya ambil sekarang boleh Rp65.000?",
        "seller": "Masih ada. Karena masih bagus, saya bisa lepas Rp70.000.",
        "buyer_final": "Baik, Rp70.000. Kita ketemu di kampus ya?",
        "seller_final": "Oke. Atur lokasi dan waktunya lewat panel COD di samping.",
    },
}
BULAN = (
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
)
IMAGE_FORMATS = {
    "image/jpeg": (".jpg", lambda data: data.startswith(b"\xff\xd8\xff")),
    "image/png": (".png", lambda data: data.startswith(b"\x89PNG\r\n\x1a\n")),
    "image/gif": (".gif", lambda data: data.startswith((b"GIF87a", b"GIF89a"))),
    "image/webp": (".webp", lambda data: len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"),
}
UPLOAD_DIR.mkdir(exist_ok=True)


def render_photo_messages(contact_id):
    photos = sorted(
        UPLOAD_DIR.glob(f"{contact_id}_*"),
        key=lambda path: path.stat().st_mtime,
    )[-20:]
    def photo_bubble(photo):
        return (
            '<div class="gelembung gelembung--saya pesan__foto-kirim">'
            f'<img src="/uploads/{escape(photo.name)}" alt="Foto yang dikirim melalui chat">'
            '<small>Foto terkirim</small>'
            '</div>'
        )

    return "".join(photo_bubble(photo) for photo in photos)


def render_cod_summary(params):
    if params.get("cod", [""])[0] != "1":
        return ""
    kategori = params.get("kategori_lokasi", ["fakultas"])[0]
    kategori_label = KATEGORI_LOKASI.get(kategori, KATEGORI_LOKASI["fakultas"])
    lokasi = params.get("lokasi_cod", [""])[0].strip() or "Belum ada titik spesifik"
    tanggal = params.get("tanggal_cod", [""])[0]
    waktu = params.get("waktu_cod", [""])[0]
    try:
        parsed_date = date.fromisoformat(tanggal)
        tanggal_label = f"{parsed_date.day} {BULAN[parsed_date.month - 1]} {parsed_date.year}"
    except ValueError:
        tanggal_label = "Tanggal belum ditentukan"
    waktu_label = f"{waktu[:2]}.{waktu[3:5]} WIB" if len(waktu) >= 5 else "Waktu belum ditentukan"
    return (
        '<section class="pesan__ringkasan" aria-live="polite">'
        '<strong>Usulan lokasi COD</strong>'
        f'<span>{escape(kategori_label)} · {escape(lokasi)}</span>'
        f'<small>{escape(tanggal_label)} · {escape(waktu_label)}</small>'
        '</section>'
    )


def render_pesan(contact_id, new_message="", params=None):
    if contact_id not in KONTAK:
        contact_id = "rina"
    params = params or {}
    contact = KONTAK[contact_id]
    cod_summary = render_cod_summary(params)
    verify_params = {"kontak": contact_id}
    cod_fields = ("kategori_lokasi", "lokasi_cod", "tanggal_cod", "waktu_cod")
    if cod_summary:
        verify_params.update({key: params.get(key, [""])[0] for key in cod_fields})
    cod_state_fields = ""
    if cod_summary:
        cod_state_fields = '<input type="hidden" name="cod" value="1">' + "".join(
            f'<input type="hidden" name="{key}" value="{escape(params.get(key, [""])[0])}">'
            for key in cod_fields
        )
    substitutions = {
        "{{CONTACT_ID}}": contact_id,
        "{{CONTACT_NAME}}": contact["nama"],
        "{{PRODUCT_NAME}}": contact["produk"],
        "{{PRODUCT_PRICE}}": contact["harga"],
        "{{PRODUCT_IMAGE}}": contact["foto"],
        "{{PRODUCT_CATEGORY}}": contact["kategori"],
        "{{PRODUCT_CONDITION}}": contact["kondisi"],
        "{{PRODUCT_DESCRIPTION}}": contact["deskripsi"],
        "{{CHAT_BUYER}}": contact["buyer"],
        "{{CHAT_SELLER}}": contact["seller"],
        "{{CHAT_BUYER_FINAL}}": contact["buyer_final"],
        "{{CHAT_SELLER_FINAL}}": contact["seller_final"],
        "{{ACTIVE_RINA}}": "aktif" if contact_id == "rina" else "",
        "{{ACTIVE_DIMAS}}": "aktif" if contact_id == "dimas" else "",
        "{{ACTIVE_AULIA}}": "aktif" if contact_id == "aulia" else "",
        "{{ACTIVE_BIMA}}": "aktif" if contact_id == "bima" else "",
        "{{VERIFIKASI_HREF}}": "/verifikasi.html?" + urlencode(verify_params),
    }
    page = (ROOT / "pesan.html").read_text(encoding="utf-8")
    page = page.replace("<!-- PESAN_BARU -->", render_photo_messages(contact_id) + new_message)
    page = page.replace("<!-- RINGKASAN_COD -->", cod_summary)
    for token, value in substitutions.items():
        page = page.replace(token, escape(value))
    page = page.replace("{{COD_STATE_FIELDS}}", cod_state_fields)
    return page


def render_detail(contact_id):
    if contact_id not in KONTAK:
        contact_id = "rina"
    contact = KONTAK[contact_id]
    page = (ROOT / "detail-barang.html").read_text(encoding="utf-8")
    substitutions = {
        "{{CONTACT_ID}}": contact_id,
        "{{CONTACT_NAME}}": contact["nama"],
        "{{PRODUCT_NAME}}": contact["produk"],
        "{{PRODUCT_PRICE}}": contact["harga"],
        "{{PRODUCT_IMAGE}}": contact["foto"],
        "{{PRODUCT_CATEGORY}}": contact["kategori"],
        "{{PRODUCT_CONDITION}}": contact["kondisi"],
        "{{PRODUCT_DESCRIPTION}}": contact["deskripsi"],
    }
    for token, value in substitutions.items():
        page = page.replace(token, escape(value))
    return page


def render_verifikasi(params):
    contact_id = params.get("kontak", ["rina"])[0]
    if contact_id not in KONTAK:
        contact_id = "rina"
    contact = KONTAK[contact_id]
    tanggal = params.get("tanggal_cod", ["2026-12-02"])[0]
    waktu = params.get("waktu_cod", ["15:00"])[0]
    kategori = params.get("kategori_lokasi", ["fakultas"])[0]
    if kategori not in KATEGORI_LOKASI:
        kategori = "fakultas"
    lokasi = params.get("lokasi_cod", ["Perpustakaan USU"])[0].strip()
    kategori_label = KATEGORI_LOKASI.get(kategori, KATEGORI_LOKASI["fakultas"])
    seller_done = params.get("seller", ["0"])[0] == "1"
    buyer_done = params.get("buyer", ["0"])[0] == "1"
    seller_photo = params.get("seller_photo", [""])[0]
    rating_seller = params.get("rating_penjual", [""])[0]
    rating_store = params.get("rating_toko", [""])[0]

    try:
        parsed_date = date.fromisoformat(tanggal)
        tanggal_label = f"{parsed_date.day} {BULAN[parsed_date.month - 1]} {parsed_date.year}"
    except ValueError:
        tanggal_label = "Tanggal belum ditentukan"
    time_label = f"{waktu[:2]}.{waktu[3:5]} WIB" if len(waktu) >= 5 else "Belum ditentukan"
    location_label = lokasi or "Belum ada titik spesifik"

    state_values = {
        "kontak": contact_id,
        "kategori_lokasi": kategori,
        "lokasi_cod": lokasi,
        "tanggal_cod": tanggal,
        "waktu_cod": waktu,
        "seller": "1" if seller_done else "0",
        "seller_photo": seller_photo,
        "buyer": "1" if buyer_done else "0",
        "rating_penjual": rating_seller,
        "rating_toko": rating_store,
    }
    hidden_fields = "".join(
        f'<input type="hidden" name="{name}" value="{escape(value)}">'
        for name, value in state_values.items()
    )
    transaction_status = "Transaksi selesai" if buyer_done else (
        "Menunggu konfirmasi pembeli" if seller_done else "Menunggu pertemuan"
    )
    transaction_substatus = "Kedua ulasan sudah dikirim" if buyer_done else (
        "Menunggu konfirmasi pembeli" if seller_done else "Menunggu verifikasi penjual"
    )
    seller_status = (
        '<span class="badge-status badge-status--info"><i class="bi bi-check-circle" aria-hidden="true"></i> Transaksi selesai</span>'
        if buyer_done else
        '<span class="badge-status badge-status--info"><i class="bi bi-hourglass-split" aria-hidden="true"></i> Menunggu konfirmasi pembeli</span>'
        if seller_done else
        '<span class="badge-status badge-status--pending"><i class="bi bi-hourglass-split" aria-hidden="true"></i> Belum mengirim verifikasi</span>'
    )
    buyer_status = (
        '<span class="badge-status badge-status--info"><i class="bi bi-check-circle" aria-hidden="true"></i> Ulasan terkirim</span>'
        if buyer_done else
        '<span class="badge-status badge-status--pending">Menunggu verifikasi penjual</span>'
        if not seller_done else ""
    )
    rating_feedback = (
        '<div class="flash flash--info rating-feedback">'
        f'<p class="body-kecil">Ulasan terkirim · Penjual: {escape(rating_seller)}/5 · Toko: {escape(rating_store)}/5</p>'
        '</div>'
        if buyer_done else ""
    )
    seller_photo_preview = (
        f'<img class="bukti-terkirim" src="/uploads/{escape(seller_photo)}" alt="Bukti foto penyerahan yang dikirim">'
        if seller_photo else ""
    )

    page = (ROOT / "verifikasi.html").read_text(encoding="utf-8")
    substitutions = {
        "{{CONTACT_ID}}": contact_id,
        "{{CONTACT_NAME}}": contact["nama"],
        "{{PRODUCT_NAME}}": contact["produk"],
        "{{PRODUCT_PRICE}}": contact["harga"],
        "{{PRODUCT_IMAGE}}": contact["foto"],
        "{{DATE_LABEL}}": tanggal_label,
        "{{TIME_LABEL}}": time_label,
        "{{LOCATION_LABEL}}": location_label,
        "{{LOCATION_CATEGORY}}": kategori_label,
        "{{TRANSACTION_STATUS}}": transaction_status,
        "{{TRANSACTION_SUBSTATUS}}": transaction_substatus,
        "{{SELLER_FIELDS_DISABLED}}": "disabled" if seller_done or buyer_done else "",
        "{{SELLER_BUTTON_STATE}}": "disabled" if seller_done or buyer_done else "",
        "{{SELLER_BUTTON_LABEL}}": "Verifikasi Terkirim" if seller_done else "Kirim Form Verifikasi Penjual",
        "{{BUYER_FIELDS_DISABLED}}": "disabled" if not seller_done or buyer_done else "",
        "{{BUYER_BUTTON_STATE}}": "disabled" if not seller_done or buyer_done else "",
        "{{BUYER_BUTTON_LABEL}}": "Transaksi Selesai" if buyer_done else "Kirim & Selesaikan Transaksi",
        "{{SELLER_STEP_CLASS}}": "selesai" if seller_done else "",
        "{{SELLER_STEP_ICON}}": "✓" if seller_done else "2",
        "{{BUYER_STEP_CLASS}}": "selesai" if buyer_done else "",
        "{{BUYER_STEP_ICON}}": "✓" if buyer_done else "3",
        "{{DONE_STEP_CLASS}}": "selesai" if buyer_done else "",
        "{{DONE_STEP_ICON}}": "✓" if buyer_done else "4",
    }
    for token, value in substitutions.items():
        page = page.replace(token, escape(value))
    html_substitutions = {
        "{{TRANSACTION_HIDDEN_FIELDS}}": hidden_fields,
        "{{SELLER_FORM_STATUS}}": seller_status,
        "{{BUYER_FORM_STATUS}}": buyer_status,
        "{{SELLER_PHOTO_PREVIEW}}": seller_photo_preview,
        "{{RATING_FEEDBACK}}": rating_feedback,
    }
    for token, value in html_substitutions.items():
        page = page.replace(token, value)
    for name, selected_rating in (("RATING_PENJUAL", rating_seller), ("RATING_TOKO", rating_store)):
        for rating in range(1, 6):
            page = page.replace(f"{{{{{name}_{rating}}}}}", "checked" if selected_rating == str(rating) else "")
    return page


def parse_request_form(content_type, body):
    if content_type.startswith("multipart/form-data"):
        message = BytesParser(policy=default).parsebytes(
            f"MIME-Version: 1.0\r\nContent-Type: {content_type}\r\n\r\n".encode("ascii") + body
        )
        fields, files = {}, {}
        for part in message.iter_parts():
            name = part.get_param("name", header="content-disposition")
            if not name:
                continue
            content = part.get_payload(decode=True) or b""
            filename = part.get_filename()
            if filename:
                files[name] = (part.get_content_type().lower(), content)
            else:
                fields[name] = content.decode("utf-8", errors="replace")
        return fields, files
    decoded = parse_qs(body.decode("utf-8"), keep_blank_values=True)
    return {key: values[-1] for key, values in decoded.items()}, {}


class WebsiteHandler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        relative = unquote(urlsplit(path).path).lstrip("/") or "index.html"
        candidate = (ROOT / relative).resolve()
        if candidate != ROOT and ROOT not in candidate.parents:
            return str(ROOT / "404.html")
        return str(candidate)

    def send_html(self, page):
        body = page.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store, max-age=0")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path)
        params = parse_qs(path.query, keep_blank_values=True)
        if path.path == "/detail-barang.html":
            contact_id = params.get("kontak", ["rina"])[0]
            self.send_html(render_detail(contact_id))
            return
        if path.path == "/verifikasi.html":
            self.send_html(render_verifikasi(params))
            return
        if path.path == "/pesan.html":
            contact_id = params.get("kontak", ["rina"])[0]
            self.send_html(render_pesan(contact_id, params=params))
            return
        super().do_GET()

    def do_POST(self):
        request_path = urlsplit(self.path).path
        if request_path not in ("/pesan.html", "/verifikasi.html"):
            self.send_error(404)
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length > MAX_PHOTO_SIZE + 256 * 1024:
            self.send_error(413, "Ukuran foto maksimal 5 MB")
            return
        content_type = self.headers.get("Content-Type", "")
        fields, files = parse_request_form(content_type, self.rfile.read(content_length))
        contact_id = fields.get("kontak", "rina")
        if contact_id not in KONTAK:
            contact_id = "rina"
        if request_path == "/verifikasi.html":
            return self.handle_verifikasi(contact_id, fields, files)
        if "multipart/form-data" in content_type:
            return self.handle_chat_message(contact_id, fields, files)
        return self.handle_cod_request(contact_id, fields)

    def handle_verifikasi(self, contact_id, fields, files):
        state = {
            "kontak": contact_id,
            "kategori_lokasi": fields.get("kategori_lokasi", "fakultas"),
            "lokasi_cod": fields.get("lokasi_cod", ""),
            "tanggal_cod": fields.get("tanggal_cod", ""),
            "waktu_cod": fields.get("waktu_cod", ""),
            "seller": fields.get("seller", "0"),
            "seller_photo": fields.get("seller_photo", ""),
            "buyer": fields.get("buyer", "0"),
            "rating_penjual": fields.get("rating_penjual", ""),
            "rating_toko": fields.get("rating_toko", ""),
        }
        action = fields.get("aksi", "")

        if action == "verifikasi-penjual":
            if fields.get("pernyataan_penjual") != "sudah-diserahkan":
                self.send_error(400, "Konfirmasi penyerahan barang terlebih dahulu")
                return
            uploaded = files.get("foto_serah")
            if not uploaded or not uploaded[1]:
                self.send_error(400, "Unggah foto bukti penyerahan barang")
                return
            mime_type, content = uploaded
            image_format = IMAGE_FORMATS.get(mime_type)
            if len(content) > MAX_PHOTO_SIZE:
                self.send_error(413, "Ukuran foto maksimal 5 MB")
                return
            if mime_type not in ("image/jpeg", "image/png", "image/webp") or not image_format or not image_format[1](content):
                self.send_error(400, "Unggah foto JPG, PNG, atau WEBP")
                return
            photo_path = UPLOAD_DIR / f"serah_{contact_id}_{uuid4().hex}{image_format[0]}"
            photo_path.write_bytes(content)
            state["seller"] = "1"
            state["seller_photo"] = photo_path.name
            state["buyer"] = "0"
            state["rating_penjual"] = ""
            state["rating_toko"] = ""
        elif action == "selesaikan-transaksi":
            if state["seller"] != "1":
                self.send_error(400, "Menunggu verifikasi penjual terlebih dahulu")
                return
            ratings = (fields.get("rating_penjual", ""), fields.get("rating_toko", ""))
            if any(rating not in {"1", "2", "3", "4", "5"} for rating in ratings):
                self.send_error(400, "Pilih ulasan bintang untuk penjual dan toko")
                return
            state["buyer"] = "1"
        else:
            self.send_error(400, "Jenis verifikasi tidak dikenal")
            return

        query = urlencode(state)
        self.send_response(303)
        self.send_header("Location", f"/verifikasi.html?{query}")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def handle_chat_message(self, contact_id, fields, files):
        new_message = ""
        text = fields.get("pesan", "").strip()
        if text:
            new_message += (
                '<div class="gelembung gelembung--saya">'
                f'<p>{escape(text)}</p><small>Pesan terkirim</small>'
                '</div>'
            )
        uploaded = files.get("foto")
        if uploaded and uploaded[1]:
            mime_type, content = uploaded
            image_format = IMAGE_FORMATS.get(mime_type)
            if len(content) > MAX_PHOTO_SIZE:
                self.send_error(413, "Ukuran foto maksimal 5 MB")
                return
            if not image_format or not image_format[1](content):
                self.send_error(400, "Unggah foto JPG, PNG, GIF, atau WEBP")
                return
            extension = image_format[0]
            photo_path = UPLOAD_DIR / f"{contact_id}_{uuid4().hex}{extension}"
            photo_path.write_bytes(content)
        elif not text:
            self.send_error(400, "Pilih foto atau tulis pesan terlebih dahulu")
            return
        params = {"kontak": [contact_id]}
        if fields.get("cod") == "1":
            params["cod"] = ["1"]
            for key in ("kategori_lokasi", "lokasi_cod", "tanggal_cod", "waktu_cod"):
                params[key] = [fields.get(key, "")]
        self.send_html(render_pesan(contact_id, new_message=new_message, params=params))

    def handle_cod_request(self, contact_id, form):
        kategori = form.get("kategori_lokasi", "fakultas")
        if kategori not in KATEGORI_LOKASI:
            kategori = "fakultas"
        lokasi = form.get("lokasi_cod", "").strip()
        tanggal = form.get("tanggal_cod", "").strip()
        waktu = form.get("waktu_cod", "").strip()
        query = urlencode({
            "kontak": contact_id,
            "cod": "1",
            "kategori_lokasi": kategori,
            "lokasi_cod": lokasi,
            "tanggal_cod": tanggal,
            "waktu_cod": waktu,
        })
        self.send_response(303)
        self.send_header("Location", f"/pesan.html?{query}")
        self.send_header("Content-Length", "0")
        self.end_headers()


if __name__ == "__main__":
    address = ("127.0.0.1", 8002)
    print(f"RekaraThrift tersedia di http://{address[0]}:{address[1]}")
    ThreadingHTTPServer(address, WebsiteHandler).serve_forever()
