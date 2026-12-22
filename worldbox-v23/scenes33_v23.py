# -*- coding: utf-8 -*-
"""Pemetaan narasi -> adegan WorldBox Owo v21 (swarm 5/7).

Sumber: ../../narasi-polos.txt (33 baris) dan
../../../v20-landscape/TABEL-NARASI-ADEGAN-V20.md (QA v20).

Aturan tiap baris: subjek + aksi + akibat memerankan kata narasi itu sendiri,
bukan papan teks / peta generik. Enam baris "Tidak" di v20 (L8, L12, L18,
L21, L24, L32) diganti adegannya total. Papan (sign) hanya menegaskan angka/
kata kunci; makna utama harus terbaca dari aksi tokoh dan akibat visualnya.

Field tiap adegan:
  location : lokasi spesifik adegan (panel kiri/kanan disebut bila kontras)
  mood     : kode mood generator (happy, laugh, focus, calm, awe, worried,
             shock, sad, proud, tired, angry); "a/b" = kiri a, kanan b
             (atau urutan tahap bila disebut di action)
  action   : aksi khas kalimat ini (bukan bobbing/melambai generik)
  actors   : tokoh yang beraksi
  props    : properti penentu makna kalimat
  sign     : teks papan persis yang boleh tampil
  akibat   : akibat visual yang terlihat sesudah aksi (bukan klaim teks)
"""

SCENES = {
    1: {
        "location": "split dua pulau identik cermin, desa dan sawah sama persis",
        "mood": "awe",
        "action": "dua kantong anggaran sama besar ditimbang seimbang, lalu kantong kiri diarahkan ke karung sembako dan kantong kanan ke jalan-jembatan-irigasi",
        "actors": ["warga kiri", "warga kanan"],
        "props": ["dua kantong anggaran sama besar", "timbangan seimbang", "karung sembako", "miniatur jalan-jembatan-irigasi"],
        "sign": "SAMA PERSIS • UANG SAMA • 10 TAHUN",
        "akibat": "panel pulau berpisah jalan: kiri menuju tumpukan sembako, kanan menuju pembangunan",
    },
    2: {
        "location": "interior rumah kayu sederhana yang sama di kedua panel (dinding papan, bukan rumah modern)",
        "mood": "calm",
        "action": "Owo kecil umur 7 berlari memeluk ibunya di dapur kayu, lalu kedua panel rumah yang sama membuka jalan masa depan yang berbeda",
        "actors": ["Owo 7", "ibu"],
        "props": ["rumah kayu", "tungku dapur", "penanda tinggi Owo 7 tahun"],
        "sign": "OWO • 7 TAHUN • SATU ANAK, DUA MASA DEPAN",
        "akibat": "Owo dan ibu yang sama berdiri di dua panel; jalan keluar rumah kiri dan kanan mulai berbeda",
    },
    3: {
        "location": "balai desa terbuka: dua papan kebijakan berhadapan, Wowo di kiri dan Wiwi di kanan sama-sama menghadap kamera depan, Owo 7 dan ibu di tengah depan sebagai penonton pilihan",
        "mood": "focus",
        "action": "Wowo menghadap kamera mempersembahkan papan kebijakannya (karung bantuan + kalender tiap bulan), Wiwi menghadap kamera mempersembahkan papan kebijakannya (jalan, jembatan, irigasi), lalu adegan beralih ke konsekuensi singkat dua universe dari pulau yang sama",
        "actors": ["Wowo menghadap kamera", "Wiwi menghadap kamera", "Owo 7", "ibu"],
        "props": ["papan kebijakan Wowo: bantuan tiap bulan", "karung bantuan", "kalender bulanan", "papan kebijakan Wiwi: jalan-jembatan-irigasi", "maket jalan", "maket jembatan", "maket irigasi", "panel konsekuensi pulau kiri", "panel konsekuensi pulau kanan"],
        "sign": "WOWO: BANTUAN TIAP BULAN | WIWI: JALAN • JEMBATAN • IRIGASI",
        "akibat": "dua universe pulau yang sama berpisah jalan: kiri menerima karung tiap bulan dengan jalan yang tetap rusak, kanan membangun jalan, jembatan, dan irigasi",
    },
    4: {
        "location": "pos bansos pulau kiri menyatu ke dapur rumah warga",
        "mood": "laugh",
        "action": "petugas membagikan sembako dari tumpukan 75% anggaran, ibu memasak sampai dapur mengepul, warga mengangkat tangan memuji pemimpinnya",
        "actors": ["pemimpin kiri", "petugas bansos", "ibu", "warga kiri"],
        "props": ["tumpukan anggaran 75%", "karung sembako", "panci mengepul"],
        "sign": "75% ANGGARAN • SEMBAKO TIAP BULAN",
        "akibat": "karung pulang ke rumah, uap dapur naik, pemimpin dipuji warga",
    },
    5: {
        "location": "lokasi pembangunan pulau kanan: jalan, jembatan, irigasi belum jadi",
        "mood": "tired",
        "action": "anggaran ditanam jadi jalan, jembatan, dan irigasi oleh pekerja, sementara warga duduk menunggu menatap karung sembako yang kosong terbalik",
        "actors": ["pekerja kanan", "warga kanan menunggu"],
        "props": ["jalan setengah jadi", "jembatan setengah jadi", "saluran irigasi", "karung sembako kosong"],
        "sign": "TIDAK ADA SEMBAKO GRATIS • MENUNGGU",
        "akibat": "bangunan naik sedikit demi sedikit, warga tetap menunggu dengan wajah tidak enak",
    },
    6: {
        "location": "split: antrean pos bansos dan warung kiri vs galian jalan kanan",
        "mood": "happy/worried",
        "action": "kiri antre rapi menerima karung beras lalu warung ramai pembeli, kanan warga mencangkul jalan sambil bertanya kapan selesai",
        "actors": ["warga kiri antre", "pedagang warung", "pekerja kanan mencangkul", "warga kanan bertanya"],
        "props": ["karung beras", "warung ramai", "cangkul", "galian jalan"],
        "sign": "KIRI: SEPERTI PESTA | KANAN: KAPAN JALANNYA SELESAI?",
        "akibat": "kiri meriah membawa pulang beras, kanan lelah menunggu jalan yang belum selesai",
    },
    7: {
        "location": "dua jalan pulang: gang desa kiri vs jalan becek kanan",
        "mood": "proud/tired",
        "action": "Owo kiri pulang memikul karung beras di bahu, Owo kanan pulang melangkah berat dengan kaki terjebak jalan becek",
        "actors": ["Owo kiri", "Owo kanan"],
        "props": ["karung beras di bahu", "jalan becek berlumpur", "chip 78%", "chip 57%"],
        "sign": "TAHUN 1 • KIRI 78% • KANAN 57%",
        "akibat": "Owo kiri sampai rumah membawa beras, Owo kanan tertinggal berjuang di becek",
    },
    8: {
        "location": "pasar pulau kiri: lapak cabai, lapak minyak, loket ongkos angkut, jalan rusak berlubang di belakang lapak",
        "mood": "shock",
        "action": "label harga cabai, minyak, dan ongkos angkut naik satu per satu di depan ibu yang kaget memegang dompet, sementara truk miring menghindari lubang jalan rusak di belakang pasar",
        "actors": ["ibu", "pedagang cabai", "pedagang minyak", "sopir angkut"],
        "props": ["cabai", "botol minyak", "label harga naik", "dompet ibu", "jalan rusak berlubang", "truk miring"],
        "sign": "CABAI ↑ • MINYAK ↑ • ONGKOS ANGKUT ↑ • JALAN RUSAK",
        "akibat": "ibu mengembalikan sebagian cabai dan minyak; beras gratis tetap ada, belanja lain makin mahal",
    },
    9: {
        "location": "lapak pasar kiri dengan kalender belanja ibu",
        "mood": "worried",
        "action": "ibu menghitung uang seminggu lalu koinnya habis saat kalender baru dicoret empat hari, karung bantuannya mencair menetes dan mengecil seperti es di bawah matahari",
        "actors": ["ibu", "Owo"],
        "props": ["koin uang seminggu", "kalender 4 hari dicoret", "karung bantuan mencair seperti es", "matahari"],
        "sign": "UANG SEMINGGU HABIS 4 HARI • NILAI BANTUAN MENYUSUT",
        "akibat": "dompet ibu kosong sebelum seminggu, karung bantuan tinggal kecil dan basah menetes",
    },
    10: {
        "location": "pos bansos kiri, antrean memanjang keluar sampai jalan lumpur",
        "mood": "worried",
        "action": "antrean makin panjang, karung diberikan ke warga bermotor bagus melewati nenek miskin, karung lain jatuh susut di lumpur, Owo 9 mengangkat tangan bertanya ke ibunya",
        "actors": ["Owo 9", "ibu", "warga antre", "nenek miskin", "warga bermotor bagus", "petugas bansos"],
        "props": ["antrean panjang", "karung bansos", "motor bagus", "jalan lumpur"],
        "sign": "TAHUN 2 • ANTRE MAKIN PANJANG • KENAPA HIDUP TIDAK LEBIH RINGAN?",
        "akibat": "nenek tidak kebagian, bantuan susut di lumpur, pertanyaan Owo menggantung tanpa jawaban",
    },
    11: {
        "location": "jalan aspal baru desa kanan menembus ladang dan pasar",
        "mood": "happy",
        "action": "truk sayur melaju tiap pagi di aspal yang menghubungkan desa (kilas truk lama terjebak lumpur memudar), label harga pasar turun, petani menanam petak tambahan",
        "actors": ["sopir truk sayur", "petani kanan", "pedagang pasar"],
        "props": ["jalan aspal", "truk sayur", "label harga turun", "petak tanam baru"],
        "sign": "DESA TERHUBUNG ASPAL • HARGA TURUN",
        "akibat": "truk lewat lancar tiap pagi, pasar lebih murah, ladang petani meluas",
    },
    12: {
        "location": "halaman rumah petani kanan, bak truk sendiri menghadap jalan aspal ke kota",
        "mood": "proud",
        "action": "petani dan keluarganya memuat krat panen sendiri ke bak truknya, menolak tawaran murah tengkulak dengan gelengan dan tangan menahan, lalu menepuk kantong berisi uang ongkos sebelum berangkat ke kota",
        "actors": ["petani kanan", "keluarga petani", "tengkulak ditolak"],
        "props": ["krat panen", "truk petani sendiri", "uang tawaran murah tengkulak", "uang ongkos di kantong"],
        "sign": "PANEN SENDIRI KE KOTA • TIDAK KE TENGKULAK",
        "akibat": "tengkulak pergi tangan kosong, truk petani berangkat, uang ongkos tetap di kantong keluarga",
    },
    13: {
        "location": "split titik balik: pasar mahal kiri vs tiga desa terhubung dan pasar hidup kanan",
        "mood": "shock/proud",
        "action": "kiri warga menatap label harga melonjak dan grafik kepuasan anjlok, kanan tiga desa terhubung jalan dan peti kas bertambah dari lapak pasar yang ramai",
        "actors": ["warga kiri kecewa", "pedagang pasar kanan", "petugas kas kanan"],
        "props": ["label harga melonjak", "grafik turun", "tiga desa terhubung", "peti kas bertambah"],
        "sign": "TAHUN 3 • KIRI 37% INFLASI 140 | KANAN 3 DESA • KAS BERTAMBAH",
        "akibat": "kiri makin tertekan harga, kanan kas daerah tumbuh dari pajak pasar yang hidup",
    },
    14: {
        "location": "sungai dan sawah kanan: jembatan baru, saluran irigasi, sawah bekas kering",
        "mood": "awe",
        "action": "kertas utang pemerintah ditukar menjadi jembatan yang berdiri, air irigasi mengalir ke sawah kering, petani memanen dua tumpukan hasil",
        "actors": ["petani kanan", "pekerja jembatan", "sopir truk"],
        "props": ["kertas utang", "jembatan", "saluran irigasi mengalir", "sawah hijau", "dua tumpukan panen"],
        "sign": "UTANG JADI ASET • PANEN DUA KALI",
        "akibat": "truk menyeberangi jembatan, sawah kering berubah hijau dan panen dua kali",
    },
    15: {
        "location": "kantor kas dan pos bansos kiri, jalan rusak terlihat dari jendela",
        "mood": "angry",
        "action": "pemimpin ragu memegang tuas pengurang bansos, warga marah mengangkat kepalan, pemimpin mengurungkan niat dan bantuan diteruskan sementara peti kas menipis",
        "actors": ["pemimpin kiri", "warga kiri marah", "petugas kas"],
        "props": ["tuas kurangi bansos", "karung bansos diteruskan", "peti kas menipis", "jalan rusak"],
        "sign": "TIDAK BERANI MENGURANGI BANSOS • KAS MENIPIS",
        "akibat": "bansos tetap jalan, kas makin tipis, jalan di luar tetap rusak",
    },
    16: {
        "location": "split desa rendah banjir kedua pulau, balai desa kiri",
        "mood": "angry",
        "action": "hujan tiga minggu merendam desa kedua pulau, truk bantuan kiri berhenti di jalan putus, warga kiri berprotes di balai desa membawa karung kosong",
        "actors": ["warga kiri protes", "sopir truk bantuan", "warga kanan kebanjiran"],
        "props": ["hujan deras", "banjir", "jalan putus", "truk bantuan berhenti", "karung kosong"],
        "sign": "TAHUN 4 • HUJAN 3 MINGGU • BANTUAN TERLAMBAT",
        "akibat": "bantuan kiri tidak sampai, protes pecah di balai desa",
    },
    17: {
        "location": "split: jalan baru kanan tiga arah vs rumah tergenang kiri",
        "mood": "focus/sad",
        "action": "tiga truk bantuan kanan datang dari tiga arah jalan baru dan air surut dalam tiga hari, Owo kanan berangkat sekolah, Owo kiri belajar di meja rumah yang masih tergenang",
        "actors": ["tiga sopir truk bantuan", "Owo kanan", "Owo kiri"],
        "props": ["tiga truk dari tiga arah", "kalender 3 hari", "tas sekolah", "meja belajar di air banjir"],
        "sign": "BANTUAN 3 ARAH • 3 HARI PULIH",
        "akibat": "jalur kanan pulih dan Owo sekolah, Owo kiri tetap belajar dengan kaki di genangan",
    },
    18: {
        "location": "split: antrean pos bansos kiri vs halte angkutan desa dan lapak pasar kota kanan",
        "mood": "worried/happy",
        "action": "Owo 12 kiri antre menerima karung yang menyusut, Owo 12 kanan naik angkutan desa berangkat ke sekolah, ibu kanan menyerahkan sayur ke pembeli kota dan menerima uang harga adil",
        "actors": ["Owo 12 kiri", "Owo 12 kanan", "ibu kanan", "pembeli kota", "sopir angkutan desa"],
        "props": ["karung menyusut", "angkutan desa", "tas sekolah", "krat sayur ibu", "uang harga adil"],
        "sign": "TAHUN 5 • OWO 12 • HARGA ADIL",
        "akibat": "kiri tetap antre bantuan menyusut, kanan Owo sampai sekolah dan ibu pulang membawa uang sayur yang adil",
    },
    19: {
        "location": "split vonis akhir periode pertama: pasar mahal kiri vs empat desa terhubung kanan",
        "mood": "sad/proud",
        "action": "warga kiri lesu di bawah label inflasi tinggi, warga kanan bangga menunjuk empat desa terhubung dan peti kas surplus yang penuh",
        "actors": ["warga kiri lesu", "warga kanan bangga", "petugas kas kanan"],
        "props": ["label inflasi 175", "empat desa terhubung", "peti kas surplus"],
        "sign": "BANSOS 11% INFLASI 175 | INFRASTRUKTUR 76% • 4 DESA • KAS SURPLUS",
        "akibat": "kontras akhir periode pertama terbaca di wajah: kiri runtuh, kanan naik dengan kas surplus",
    },
    20: {
        "location": "balai desa terbuka lima tahun kemudian: dua papan kebijakan berhadapan lagi, Wowo di kiri dan Wiwi di kanan sama-sama menghadap kamera depan, panel bukti dua universe di bawah mereka",
        "mood": "focus",
        "action": "Wowo menghadap kamera mempersembahkan papan 'bantuan ditambah', Wiwi menghadap kamera mempersembahkan papan 'jalan dirawat dan diperluas'; Owo 12 dan ibu di tengah menunjuk bukti lima tahun di dua universe (kiri harga naik dan kepuasan runtuh, kanan empat desa terhubung dan kas surplus), lalu konsekuensi kedua kebijakan berlanjut di pulau masing-masing",
        "actors": ["Wowo menghadap kamera", "Wiwi menghadap kamera", "ibu", "Owo 12"],
        "props": ["papan kebijakan Wowo: bantuan ditambah", "tumpukan karung bantuan", "papan kebijakan Wiwi: jalan dirawat dan diperluas", "jalan aspal diperluas", "panel bukti pulau kiri: harga naik, 11%", "panel bukti pulau kanan: 4 desa terhubung, 76%, kas surplus"],
        "sign": "DUA KEBIJAKAN LAGI • BUKTI 5 TAHUN, BUKAN JANJI TERCEPAT",
        "akibat": "pilihan dibaca dari bukti yang terlihat sendiri: universe kiri makin tertekan harga, universe kanan makin terhubung dengan kas surplus",
    },
    21: {
        "location": "triptych kanan (halte angkutan, pasar ramai, gerbang sekolah kota) vs antrean pos bansos kiri",
        "mood": "happy/tired",
        "action": "angkutan desa kanan bertambah berangkat bergantian, pasar kanan makin ramai, anak-anak naik angkutan ke sekolah kota tanpa berjalan berjam-jam, sementara antrean kiri tetap sama tiap bulan",
        "actors": ["sopir angkutan desa", "pedagang dan pembeli pasar", "anak-anak desa", "warga kiri antre"],
        "props": ["tiga angkutan desa", "pasar ramai", "gerbang sekolah kota", "jam perjalanan singkat", "antrean bulanan kiri"],
        "sign": "TAHUN 6 • ANGKUTAN BERTAMBAH • PASAR RAMAI • SEKOLAH KE KOTA",
        "akibat": "kanan bergerak cepat ke pasar dan sekolah kota, kiri tetap mengantre setiap bulan",
    },
    22: {
        "location": "split warung ibu kiri vs meja kemas sayur dan meja belajar kanan",
        "mood": "tired/focus",
        "action": "Owo kiri membantu ibu menunggu dagangan yang terlambat datang di rak kosong, Owo kanan membantu ibu mengemas sayur lalu belajar sore hari",
        "actors": ["Owo kiri", "ibu kiri", "Owo kanan", "ibu kanan"],
        "props": ["rak warung kosong", "jam menunggu", "krat sayur dikemas", "buku belajar sore"],
        "sign": "WAKTU SAMA • JALANNYA BERBEDA",
        "akibat": "waktu Owo kiri habis menunggu dagangan, Owo kanan masih sempat belajar",
    },
    23: {
        "location": "split deretan rumah tepi jalan kanan vs rumah kiri yang tidak berubah",
        "mood": "proud/sad",
        "action": "tukang kanan mengganti atap dan memperkuat dinding, warung kecil bermunculan di tepi jalan, ibu kiri menyerahkan seluruh penghasilan untuk kebutuhan hari ini sampai dompet kosong di depan rumah yang tetap sama",
        "actors": ["tukang kanan", "pemilik warung baru", "ibu kiri"],
        "props": ["atap baru", "dinding diperkuat", "warung tepi jalan", "dompet kosong", "rumah kiri tidak berubah"],
        "sign": "TAHUN 7 • RUMAH MEMBAIK | PENGHASILAN HABIS HARI INI",
        "akibat": "rumah dan warung kanan tumbuh, rumah kiri tetap sama karena uang habis hari itu juga",
    },
    24: {
        "location": "jalan lumpur kiri, petani membawa karung hasil kerja",
        "mood": "tired",
        "action": "petani kiri berlari sekuat tenaga di lumpur membawa karung hasil, tetapi koin ongkos, label harga mahal, dan jam waktu hilang terlepas memotong karungnya sampai menyusut dan ia tidak maju-maju",
        "actors": ["petani kiri berlari di lumpur"],
        "props": ["lumpur dalam", "karung hasil menyusut", "koin ongkos terlepas", "label harga mahal", "jam waktu hilang"],
        "sign": "BUKAN MALAS • HASIL DIPOTONG ONGKOS, HARGA, WAKTU",
        "akibat": "kerja keras berlari di lumpur, hasil tinggal sedikit dan posisi tidak bergerak",
    },
    25: {
        "location": "split badai: atap roboh dan pelabuhan tertutup gelombang, jalan darat kanan, desa terluar kiri",
        "mood": "shock/angry",
        "action": "angin merobohkan atap dan gelombang menutup pelabuhan, truk bantuan obat dan makanan kanan tiba hari yang sama lewat jalan darat, desa terluar kiri terisolasi dan warga berprotes",
        "actors": ["sopir truk bantuan kanan", "warga kanan", "warga desa terluar kiri protes"],
        "props": ["atap roboh", "pelabuhan tertutup gelombang", "truk obat dan makanan", "jalan darat", "desa terisolasi"],
        "sign": "TAHUN 8 • BADAI • TRUK TIBA HARI YANG SAMA LEWAT DARAT",
        "akibat": "kanan tertolong hari itu juga, kiri terisolasi berhari-hari dan protes kembali pecah",
    },
    26: {
        "location": "split perbaikan atap dan pelabuhan kanan vs peti kas kiri",
        "mood": "focus/worried",
        "action": "tukang kanan memakai kas surplus memperbaiki atap dan pelabuhan, petugas kiri menguras sisa kas untuk bantuan darurat sampai peti nyaris kosong",
        "actors": ["tukang kanan", "petugas kas kanan", "petugas kas kiri", "warga kiri penerima darurat"],
        "props": ["peti kas surplus", "atap diperbaiki", "pelabuhan diperbaiki", "peti kas nyaris kosong", "karung bantuan darurat"],
        "sign": "MEMPERBAIKI SEBABNYA | MENAMBAL AKIBATNYA",
        "akibat": "kanan pulih dari sebabnya, kas kiri habis menambal akibat",
    },
    27: {
        "location": "pos bantuan kiri tahun kesembilan, jam besar menunjukkan keterlambatan",
        "mood": "worried",
        "action": "petugas mengangkat bahu di depan peti kas minus, bantuan datang terlambat dan karungnya berkurang kecil, warga cemas memegang dompet dan perut sambil menunggu kepastian",
        "actors": ["petugas bansos", "warga kiri cemas", "ibu"],
        "props": ["peti kas minus", "jam keterlambatan", "karung bantuan berkurang", "dompet kosong"],
        "sign": "TAHUN 9 • KAS MINUS • BANTUAN TIDAK PASTI",
        "akibat": "rakyat yang dulu bergantung kini cemas setiap bulan menunggu bantuan yang tak pasti",
    },
    28: {
        "location": "pasar hidup kanan dan peti kas daerah",
        "mood": "happy",
        "action": "lebih banyak orang berjualan dan truk lewat, koin berputar dari pembeli ke pedagang ke petani ke warung lalu sebagian masuk kas, papan pajak tetap tidak naik",
        "actors": ["pedagang pasar", "petani kanan", "sopir truk", "petugas kas"],
        "props": ["lapak pasar ramai", "truk lewat", "koin berputar antar warga", "peti kas bertambah", "papan pajak tetap"],
        "sign": "KAS BERTAMBAH • PAJAK TIDAK DINAIKKAN • UANG BERPUTAR DI DESA",
        "akibat": "kas kanan terus bertambah karena pasar hidup, bukan karena pajak dinaikkan",
    },
    29: {
        "location": "split jalan antar desa kiri vs koperasi sayur kanan dekat rumah ibu",
        "mood": "tired/proud",
        "action": "Owo 17 kiri lulus lalu berjalan dari desa ke desa membawa map lamaran dan ditolak di pintu-pintu, Owo 17 kanan lulus lalu bekerja menimbang dan mengemas sayur di koperasi warga dekat rumah ibunya",
        "actors": ["Owo 17 kiri", "Owo 17 kanan", "ibu kanan", "warga koperasi"],
        "props": ["ijazah dan map lamaran", "jalan antar desa", "koperasi sayur", "timbangan sayur", "rumah ibu dekat koperasi"],
        "sign": "TAHUN 10 • OWO 17 • KOPERASI SAYUR WARGA",
        "akibat": "Owo kiri terus berjalan mencari kerja, Owo kanan bekerja tidak jauh dari rumah ibunya",
    },
    30: {
        "location": "split vonis akhir dua pulau dengan peti kas masing-masing",
        "mood": "sad/proud",
        "action": "warga kiri lesu di samping peti kas minus yang kosong, warga kanan bangga di samping empat desa terhubung dan peti kas hampir dua kali lipat penuh",
        "actors": ["warga kiri lesu", "warga kanan bangga", "Owo 17"],
        "props": ["peti kas minus kosong", "empat desa terhubung", "peti kas hampir dua kali lipat"],
        "sign": "10 TAHUN • BANSOS 12% KAS MINUS | INFRASTRUKTUR 77% KAS HAMPIR 2x",
        "akibat": "angka akhir terbaca bersama wajah dan kas: kiri tetap rendah minus, kanan tinggi surplus",
    },
    31: {
        "location": "split pos bantuan berhenti kiri vs jalan menuju pasar ikan kanan",
        "mood": "sad/awe",
        "action": "kilas kemenangan bansos tahun pertama memudar, pos bantuan kiri berhenti dan karung hilang membuat Owo sedih, di kanan warga berjalan berulang kali di jalan menuju pasar ikan membawa ikan pulang",
        "actors": ["Owo 17 kiri sedih", "warga kanan ke pasar ikan", "pedagang ikan"],
        "props": ["kilas chip 78% tahun pertama", "pos bantuan berhenti", "satu ikan pemberian habis", "jalan ke pasar ikan", "pasar ikan ramai"],
        "sign": "BANSOS MENANG TAHUN PERTAMA • MEMBERI IKAN vs MEMBANGUN JALAN KE PASAR IKAN",
        "akibat": "bantuan yang berhenti terasa menyakitkan, jalan ke pasar ikan tetap dipakai setiap hari",
    },
    32: {
        "location": "meja makan rumah lalu jalan aspal menuju pasar dan sekolah, satu urutan tiga tahap",
        "mood": "calm/proud",
        "action": "Owo duduk makan nasi hari ini, tangan bantuan menolongnya berdiri, lalu tangan itu lepas dan Owo berjalan sendiri di jalan aspal menuju besok tanpa ditopang",
        "actors": ["Owo", "ibu", "tangan bantuan"],
        "props": ["semangkuk nasi", "meja makan", "tangan menolong berdiri", "jalan aspal ke pasar dan sekolah"],
        "sign": "MAKAN HARI INI → BANTUAN MENOLONG BERDIRI → JALAN MEMBUAT BERJALAN SENDIRI",
        "akibat": "sesudah makan dan ditolong berdiri, Owo melangkah sendiri menjauh tanpa topangan",
    },
    33: {
        "location": "persimpangan pilihan: tumpukan bantuan sekarang vs jalan aspal selamanya ke horizon",
        "mood": "focus",
        "action": "Owo 17 berdiri di tengah persimpangan menunjuk dua pilihan bergantian lalu menatap penonton dan menunjuk papan komentar kosong sambil memegang pensil",
        "actors": ["Owo 17"],
        "props": ["tumpukan karung bantuan sekarang", "jalan aspal selamanya", "papan komentar kosong", "pensil"],
        "sign": "PILIH MANA? BAGI-BAGI BANTUAN SEKARANG ATAU BANGUN JALAN SELAMANYA? TULIS DI KOMENTAR + ALASANNYA",
        "akibat": "pilihan diserahkan ke penonton dengan ajakan menulis komentar dan alasan",
    },
}

__all__ = ["SCENES"]


# =====================================================================
# PATCH v23 (subagen 7/10 NARASI-ADEGAN) — salinan scenes33.py di atas
# TIDAK ditimpa; layer ini memperbaiki 24 baris non-penuh v22
# (9 penuh / 9 sebagian / 15 salah, LAPORAN-V22.md) agar tiap baris
# menunjukkan SUBJEK + AKSI + AKIBAT persis narasi, terbaca tanpa
# bergantung papan teks. Audit: AUDIT-NARASI-ADEGAN-V23.md
#
# Perbaikan sistemik:
# 1. Penanda universe BENAR & selalu ada: kiri oranye "VERSI BANSOS",
#    kanan biru "VERSI INFRASTRUKTUR" (v22: banner terbalik 14 baris,
#    lalu dimatikan -> adegan samping tanpa penanda). Konsep mas:
#    1 pulau yang sama, 2 versi — bukan 2 pulau.
# 2. Baris kontras digambar SPLIT kiri/kanan dalam satu frame
#    (v22: kedua pihak sering di satu lokasi yang sama / satu pihak
#    hilang: L6,13,17,18,19,23,25,26,29,30,31).
# 3. Akibat digambar sebagai benda/keadaan, bukan sign: kalender
#    4 hari dicoret (L9), kas berlevel/minus (L13,15,19,26,27,30),
#    grafik angka (L7,13,19,30), 3 truk 3 arah (L17), motor salah
#    sasaran + nenek terlewat (L10), tengkulak ditolak X (L12),
#    papan komentar+pensil (L33), dst.
# API integrasi render: draw_scene_v23(line, t, u) -> PIL 960x540,
# pengganti scene21.draw_scene untuk beat samping. SCENES tetap
# kompatibel (field lama + audit_v22 + v23_patch per baris).
# =====================================================================
import math as _math
from PIL import Image as _Image, ImageDraw as _ID, ImageFont as _IF
import locations as _loc, actions_v23 as _act, scene21 as _s21

AUDIT_V22 = {**{i: "penuh" for i in (2, 3, 4, 8, 11, 20, 22, 24, 28)},
             **{i: "sebagian" for i in (1, 7, 9, 10, 12, 14, 16, 21, 32)},
             **{i: "salah" for i in (5, 6, 13, 15, 17, 18, 19, 23, 25, 26, 27, 29, 30, 31, 33)}}

V23_PATCH = {
 1: "dua mini-pulau IDENTIK + timbangan uang sama + panah akibat: kiri ke karung, kanan ke jalan/jembatan/irigasi; tag 1 PULAU 2 VERSI",
 2: "rumah kayu sama di dua panel mini + jalan keluar bercabang (karung vs aspal) = satu anak dua masa depan",
 3: "dipertahankan (papan kebijakan depan + panel konsekuensi) + tag universe",
 4: "dipertahankan + pai 75% anggaran + Wowo dipuji warga celebrate + tag BANSOS",
 5: "tambah jembatan setengah jadi + irigasi + karung kosong terbalik di depan warga menunggu; tag INFRASTRUKTUR",
 6: "SPLIT: kiri antre+karung+warung ramai, kanan cangkul+bertanya di galian (v22 kanan mencangkul di pos bansos)",
 7: "Owo kanan TIDAK lagi memikul karung: terjebak becek; chip grafik 78 vs 57 sebagai benda",
 8: "dipertahankan + tag BANSOS",
 9: "kalender 7 hari dicoret 4 + matahari mencairkan karung (menetes, mengecil) + dompet kosong",
 10: "salah sasaran digambar: motor bagus membawa karung melewati nenek; karung susut di lumpur; Owo 9 bertanya",
 11: "dipertahankan + label harga TURUN + petak tanam baru + tag INFRASTRUKTUR",
 12: "tengkulak diberi tanda X ditolak + koin ongkos di kantong petani + truk berangkat ke kota",
 13: "SPLIT titik balik: kiri harga melonjak+grafik 37/inflasi 140, kanan 3 desa terhubung+kas bertambah",
 14: "kertas UTANG -> panah -> jembatan+irigasi+sawah; dua tumpukan panen = panen 2x",
 15: "Wowo ragu di tuas KURANGI BANSOS, warga marah, karung diteruskan, kas menipis, jalan rusak tetap",
 16: "SPLIT banjir dua versi + truk bantuan berhenti di jalan PUTUS + kalender hujan 3 minggu + protes balai",
 17: "3 truk dari 3 arah (panah) + kalender 3 hari + Owo kanan ke sekolah; Owo kiri belajar di rumah tergenang",
 18: "SPLIT: Owo 12 kiri antre karung menyusut; kanan naik angkutan ke sekolah + ibu jual sayur harga adil (koin)",
 19: "SPLIT vonis: kiri grafik 11 + inflasi 175 lesu; kanan 4 desa + kas surplus penuh + grafik 76",
 20: "dipertahankan (kebijakan lagi + panel bukti) + tag universe",
 21: "tambah anak-anak ke gerbang sekolah kota + 2 angkutan; antrean kiri tetap (split)",
 22: "dipertahankan + rak warung kosong + jam menunggu vs kemas+belajar (split)",
 23: "SPLIT: kanan atap baru+dinding kuat+warung tepi jalan; kiri rumah sama persis + dompet kosong",
 24: "dipertahankan + tag BANSOS",
 25: "SPLIT badai: atap roboh+gelombang tutup pelabuhan; kanan truk obat/makanan tiba hari sama lewat darat; kiri desa terluar terisolasi+protes",
 26: "SPLIT kas: kanan surplus -> perbaiki atap+pelabuhan; kiri kas nyaris kosong -> karung darurat",
 27: "kas MINUS merah di bawah nol + jam terlambat + karung berkurang kecil + warga cemas",
 28: "dipertahankan + kas bertambah + papan PAJAK TETAP (harga datar) + tag INFRASTRUKTUR",
 29: "SPLIT: Owo kiri map lamaran ditolak X di pintu desa-desa; Owo kanan kerja koperasi dekat rumah ibu",
 30: "SPLIT vonis akhir: grafik 12 + kas minus kosong vs grafik 77 + 4 desa + kas hampir 2x penuh",
 31: "kiri pos bantuan BERHENTI (karung X, chip 78% tahun pertama memudar); kanan jalan aspal ke pasar ikan dipakai berulang",
 32: "tiga tahap benda: mangkuk nasi -> tangan menolong berdiri -> Owo berjalan sendiri di aspal (tangan lepas)",
 33: "persimpangan pilihan benda: tumpukan karung SEKARANG vs jalan SELAMANYA + papan komentar kosong + pensil di tangan Owo",
}
for _i, _s in SCENES.items():
    _s["audit_v22"] = AUDIT_V22[_i]
    _s["v23_patch"] = V23_PATCH[_i]
    _s["location"] = _s["location"].replace("dua pulau identik cermin", "satu pulau yang sama, dua versi cermin")
    _s["sign"] = _s["sign"].replace("KIRI", "BANSOS").replace("KANAN", "INFRASTRUKTUR")

_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def _F(sz):
    try: return _IF.truetype(_FONT, sz)
    except Exception: return _IF.load_default()
ORANGE, BLUE, INK, CREAM = (215, 140, 30), (35, 120, 200), (50, 40, 30), (255, 250, 235)
GY = 452

# line: (location, sign_pendek, split?, [(x,h,mood,action,shirt,flip,prop)])
CFG_V23 = {
 1: ("persimpangan", "UANG SAMA • PILIHAN 10 TAHUN", "both", [(255,190,"awe","point_promise",(230,170,40),False,None),(705,190,"awe","point_promise",(40,140,200),True,None)]),
 2: ("rumah_kayu", "OWO 7 TAHUN • SATU ANAK, DUA MASA DEPAN", "both", [(400,155,"happy","celebrate",(60,150,230),False,None),(575,210,"calm","pack_veg",(200,90,140),True,None)]),
 4: ("pos_bansos", "SEMBAKO TIAP BULAN • DAPUR MENGEPUL", "L", [(150,205,"proud","point_promise",(230,170,40),False,None),(390,205,"laugh","load_crate",(240,240,240),False,None),(610,200,"laugh","pack_veg",(200,90,140),False,None),(820,195,"celebrate","celebrate",(80,180,90),True,None)]),
 5: ("ladang_truk", "TIDAK ADA SEMBAKO GRATIS • MENUNGGU", "R", [(250,205,"tired","wait_sad",(150,150,160),False,None),(620,210,"focus","dig",(230,120,40),True,None),(835,205,"focus","dig",(90,170,90),True,None)]),
 6: ("pos_bansos", "SEPERTI PESTA vs KAPAN SELESAI?", "split", [(150,200,"laugh","queue",(200,90,140),False,None),(330,175,"happy","walk_carry",(60,150,230),False,None),(650,205,"question","dig",(230,120,40),True,None),(835,200,"worried","wait_sad",(150,150,160),True,None)]),
 7: ("halte_jalan", "TAHUN 1: MENANG TELAK vs BECEK", "split", [(240,175,"happy","walk_carry",(60,150,230),False,None),(720,175,"tired","wait_sad",(90,110,140),True,None)]),
 8: ("pasar", "HARGA NAIK DIAM-DIAM", "L", [(360,215,"shock","count_money",(200,90,140),False,None),(660,205,"worried","sell_market",(80,180,90),True,None)]),
 9: ("pasar", "UANG SEMINGGU HABIS 4 HARI", "L", [(330,215,"worried","count_money",(200,90,140),False,None),(560,170,"sad","wait_sad",(60,150,230),True,None)]),
 10: ("pos_bansos", "ANTRE PANJANG • SALAH SASARAN", "L", [(140,180,"tired","wait_sad",(170,160,200),False,None),(330,185,"question","queue",(60,150,230),False,None),(520,200,"worried","queue",(200,90,140),False,None),(700,205,"proud","load_crate",(230,170,40),True,None)]),
 11: ("ladang_truk", "ASPAL! TRUK TIAP PAGI • HARGA TURUN", "R", [(260,205,"proud","pack_veg",(80,180,90),False,None),(500,200,"happy","load_crate",(60,150,230),False,None)]),
 12: ("ladang_truk", "PANEN SENDIRI KE KOTA", "R", [(270,210,"proud","load_crate",(80,180,90),False,None),(500,205,"happy","pack_veg",(200,90,140),False,None),(825,200,"sad","wait_sad",(90,90,90),True,None)]),
 13: ("pasar", "TAHUN 3: TITIK BALIK", "split", [(240,205,"shock","count_money",(200,90,140),False,None),(720,205,"proud","sell_market",(80,180,90),True,None)]),
 14: ("jembatan", "UTANG JADI ASET • PANEN DUA KALI", "R", [(270,200,"proud","pack_veg",(80,180,90),False,None),(560,195,"happy","walk_carry",(60,150,230),True,None)]),
 15: ("balai_protes", "TIDAK BERANI MENGURANGI BANSOS", "L", [(170,210,"worried","point_promise",(230,170,40),False,None),(450,205,"angry","protest",(200,60,50),False,None),(640,205,"angry","protest",(230,120,40),True,None)]),
 16: ("balai_protes", "TAHUN 4: BANJIR • BANTUAN TERLAMBAT", "split", [(200,205,"angry","protest",(200,60,50),False,None),(380,200,"worried","walk_carry",(200,90,140),False,None),(720,200,"worried","wait_sad",(90,110,140),True,None)]),
 17: ("halte_jalan", "BANTUAN 3 ARAH • 3 HARI PULIH", "split", [(170,165,"sad","study",(60,150,230),False,None),(700,170,"happy","walk_carry",(60,150,230),False,None)]),
 18: ("halte_jalan", "TAHUN 5 • OWO 12 TAHUN", "split", [(190,180,"worried","queue",(90,110,140),False,None),(590,175,"happy","walk_carry",(60,150,230),False,None),(845,200,"proud","sell_market",(200,90,140),True,None)]),
 19: ("pasar", "AKHIR PERIODE PERTAMA", "split", [(240,205,"sad","wait_sad",(150,150,160),False,None),(720,205,"celebrate","celebrate",(80,180,90),True,None)]),
 21: ("pasar", "TAHUN 6: MAKIN LEBAR BEDANYA", "split", [(170,200,"tired","queue",(150,150,160),False,None),(560,205,"proud","sell_market",(80,180,90),False,None),(800,170,"happy","walk_carry",(60,150,230),True,None)]),
 22: ("warung", "WAKTU SAMA • JALANNYA BERBEDA", "split", [(170,185,"worried","wait_sad",(90,110,140),False,None),(340,200,"worried","wait_sad",(200,90,140),True,None),(610,200,"happy","pack_veg",(200,90,140),False,None),(820,180,"focus","study",(60,150,230),True,None)]),
 23: ("warung", "TAHUN 7: RUMAH MEMBAIK vs TETAP SAMA", "split", [(230,205,"sad","count_money",(200,90,140),False,None),(650,210,"proud","repair_roof",(230,120,40),False,None),(850,200,"happy","sell_market",(80,180,90),True,None)]),
 24: ("ladang_truk", "BUKAN MALAS: BERLARI DI LUMPUR", "L", [(480,215,"tired","run_mud",(200,60,50),False,None)]),
 25: ("pelabuhan_badai", "TAHUN 8: BADAI BESAR", "split", [(190,205,"angry","protest",(200,60,50),False,None),(700,205,"proud","load_crate",(40,140,200),True,None)]),
 26: ("pelabuhan_badai", "MEMPERBAIKI SEBAB vs MENAMBAL AKIBAT", "split", [(230,205,"worried","count_money",(150,150,160),False,None),(680,210,"proud","repair_roof",(230,120,40),False,None)]),
 27: ("pos_bansos", "TAHUN 9: KAS MINUS • BANTUAN TIDAK PASTI", "L", [(240,205,"worried","queue",(200,90,140),False,None),(470,200,"worried","queue",(150,150,160),False,None),(700,205,"sad","wait_sad",(230,170,40),True,None)]),
 28: ("pasar", "PASAR HIDUP • UANG BERPUTAR DI DESA", "R", [(250,205,"proud","sell_market",(80,180,90),False,None),(520,200,"happy","count_money",(200,90,140),False,None),(790,205,"happy","load_crate",(60,150,230),True,None)]),
 29: ("koperasi", "TAHUN 10 • OWO 17 TAHUN", "split", [(220,210,"tired","walk_carry",(90,110,140),False,None),(700,210,"proud","pack_veg",(60,150,230),True,None)]),
 30: ("persimpangan", "ANGKA AKHIR 10 TAHUN", "split", [(240,205,"sad","wait_sad",(150,150,160),False,None),(720,205,"proud","celebrate",(80,180,90),True,None)]),
 31: ("pasar", "MEMBERI IKAN vs JALAN KE PASAR IKAN", "split", [(220,205,"sad","wait_sad",(60,150,230),False,None),(700,200,"proud","walk_carry",(40,140,200),True,None)]),
 32: ("persimpangan", "MAKAN HARI INI → JALAN MENUJU BESOK", "none", [(480,215,"proud","eat_stand_walk",(60,150,230),False,None)]),
 33: ("persimpangan", "KALAU KAMU JADI PEMIMPIN 10 TAHUN?", "none", [(480,215,"question","point_promise",(60,150,230),False,None)]),
}

def _chip(d, cx, cy, text, fill, fg=(255,255,255), sz=19):
    f = _F(sz); w = d.textlength(text, font=f) + 26
    d.rounded_rectangle([cx-w/2, cy-19, cx+w/2, cy+19], 9, fill=fill, outline=(70,50,30), width=3)
    d.text((cx, cy), text, font=f, fill=fg, anchor="mm"); return w
def _arrow(d, x0, y0, x1, y1, col=(200,70,50), w=7):
    d.line([(x0,y0),(x1,y1)], fill=col, width=w)
    a = _math.atan2(y1-y0, x1-x0)
    for s in (2.6, -2.6):
        d.line([(x1,y1),(x1+20*_math.cos(a+s), y1+20*_math.sin(a+s))], fill=col, width=w)
def _xmark(d, cx, cy, r=26):
    d.line([(cx-r,cy-r),(cx+r,cy+r)], fill=(215,45,35), width=9)
    d.line([(cx-r,cy+r),(cx+r,cy-r)], fill=(215,45,35), width=9)
def _coin(d, cx, cy, r=24, lab="$"):
    d.ellipse([cx-r,cy-r,cx+r,cy+r], fill=(240,205,90), outline=(150,110,30), width=3)
    d.text((cx,cy), lab, font=_F(int(r*1.1)), fill=(120,85,20), anchor="mm")
def _kas(d, cx, cy, level, lab):
    d.rectangle([cx-58,cy-42,cx+58,cy+42], fill=(150,110,60), outline=(90,65,35), width=4)
    d.rectangle([cx-58,cy-42,cx+58,cy-18], fill=(120,85,45))
    if level >= 0:
        h = int(52*min(1.0, level))
        if h: d.rectangle([cx-48,cy+34-h,cx+48,cy+34], fill=(240,205,90))
    else:
        d.rectangle([cx-48,cy+6,cx+48,cy+34], fill=(215,45,35))
        d.text((cx,cy+20), "MINUS", font=_F(17), fill=(255,255,255), anchor="mm")
    d.text((cx,cy-30), "KAS", font=_F(19), fill=CREAM, anchor="mm")
    _chip(d, cx, cy+66, lab, (90,65,35), sz=17)
def _cal(d, cx, cy, marks, total, lab):
    d.rounded_rectangle([cx-52,cy-46,cx+52,cy+46], 8, fill=(255,255,255), outline=(120,120,120), width=3)
    d.rectangle([cx-52,cy-46,cx+52,cy-24], fill=(210,70,60))
    for i in range(total):
        gx, gy = cx-38+(i%7)*13, cy-12+(i//7)*20
        d.rectangle([gx,gy,gx+10,gy+14], fill=(240,205,90) if i < marks else (225,225,225))
        if i < marks:
            d.line([(gx,gy),(gx+10,gy+14)], fill=(200,50,40), width=2)
            d.line([(gx+10,gy),(gx,gy+14)], fill=(200,50,40), width=2)
    _chip(d, cx, cy+70, lab, (160,50,40), sz=17)
def _price(d, cx, cy, lab, up=True):
    d.rounded_rectangle([cx-56,cy-30,cx+56,cy+30], 8, fill=(255,245,220), outline=(200,60,40) if up else (60,160,80), width=3)
    d.text((cx,cy-12), lab, font=_F(18), fill=INK, anchor="mm")
    if up: _arrow(d, cx-28, cy+18, cx+28, cy+2, (215,45,35), 6)
    elif up is False: _arrow(d, cx-28, cy+2, cx+28, cy+18, (50,160,80), 6)
    else: d.line([(cx-28,cy+10),(cx+28,cy+10)], fill=(90,90,90), width=6)
def _graph(d, cx, cy, val, lab, col):
    h = int(8+val*1.5)
    d.rectangle([cx-34,cy-h,cx+34,cy], fill=col, outline=(70,50,30), width=3)
    d.text((cx,cy-h-20), f"{val}%", font=_F(26), fill=col, anchor="mm")
    _chip(d, cx, cy+24, lab, col, sz=16)
def _house(d, cx, cy, s=1.0, kind="good"):
    w, h = 62*s, 52*s
    wall = (245,230,200) if kind != "old" else (205,190,165)
    roof = (170,80,55) if kind == "good" else (130,110,95)
    d.rectangle([cx-w/2,cy-h/2,cx+w/2,cy+h/2], fill=wall, outline=(120,90,60), width=3)
    if kind == "broken":
        d.polygon([(cx-w/2-8,cy-h/2),(cx-6,cy-h/2-30*s),(cx+10,cy-h/2-6)], fill=roof)
        d.polygon([(cx+16,cy-h/2+4),(cx+w/2+14,cy-h/2+22*s),(cx+w/2-4,cy-h/2-2)], fill=roof)
    else:
        d.polygon([(cx-w/2-9,cy-h/2),(cx,cy-h/2-32*s),(cx+w/2+9,cy-h/2)], fill=roof)
    d.rectangle([cx-9*s,cy+2,cx+9*s,cy+h/2], fill=(120,80,45))
    d.rectangle([cx-w/2+8*s,cy-14*s,cx-w/2+22*s,cy], fill=(170,220,245))
def _road(d, cx, cy, w=190, broken=False):
    d.polygon([(cx-w/2,cy+34),(cx+w/2,cy+34),(cx+w/4,cy-34),(cx-w/4,cy-34)],
              fill=(150,115,75) if broken else (70,70,78), outline=(60,50,40))
    if broken:
        for i,px in enumerate((cx-50,cx+5,cx+55)):
            d.ellipse([px-30,cy-8+i*14,px+30,cy+10+i*14], fill=(105,80,52))
        d.line([(cx-70,cy+30),(cx-20,cy-2),(cx+30,cy+16),(cx+72,cy-18)], fill=(60,45,30), width=5)
    else:
        for i in range(3):
            yy = cy+18-i*22; ww = 8-i*2
            d.rectangle([cx-ww//2,yy,cx+ww//2+1,yy+13], fill=(250,215,90))
def _bridge(d, cx, cy):
    d.arc([cx-80,cy-52,cx+80,cy+52], 180, 360, fill=(200,70,50), width=11)
    d.line([(cx-80,cy),(cx+80,cy)], fill=(200,70,50), width=7)
    d.rectangle([cx-70,cy+10,cx+70,cy+40], fill=(80,170,230))
def _canal(d, cx, cy):
    for i in range(3):
        d.rectangle([cx-75,cy+i*16,cx+75,cy+10+i*16], fill=(80,170,230) if i%2==0 else (95,200,90))
    _chip(d, cx, cy+66, "IRIGASI", (35,120,200), sz=16)
def _desa(d, cx, cy, n, lab):
    _road(d, cx, cy+52, 230)
    for i in range(n):
        _house(d, cx-(n-1)*52+i*104, cy-6, 0.72, "good")
    _chip(d, cx, cy-74, lab, (50,140,80), sz=17)
def _clock(d, cx, cy, lab):
    d.ellipse([cx-40,cy-40,cx+40,cy+40], fill=CREAM, outline=(80,60,40), width=5)
    d.line([(cx,cy),(cx+24,cy-18)], fill=INK, width=5); d.line([(cx,cy),(cx-6,cy-30)], fill=INK, width=5)
    _chip(d, cx, cy+62, lab, (200,60,40), sz=16)
def _island(d, cx, cy, lab, col):
    d.ellipse([cx-105,cy-58,cx+105,cy+58], fill=(80,170,230))
    d.ellipse([cx-88,cy-46,cx+88,cy+46], fill=(120,195,95))
    _house(d, cx-38, cy-8, 0.62, "good"); _house(d, cx+34, cy+2, 0.52, "good")
    for i in range(4):
        d.rectangle([cx-70+i*36,cy+24,cx-40+i*36,cy+36], fill=(240,205,90) if i%2 else (95,200,90))
    _chip(d, cx, cy+84, lab, col, sz=16)
def _motor(d, cx, cy):
    for wx in (cx-42, cx+42):
        d.ellipse([wx-17,cy-4,wx+17,cy+30], fill=(35,35,40)); d.ellipse([wx-6,cy+7,wx+6,cy+19], fill=(200,200,200))
    d.line([(cx-42,cy+12),(cx-8,cy-24),(cx+30,cy-24),(cx+42,cy+12)], fill=(200,50,50), width=9)
    d.rectangle([cx-34,cy-36,cx+8,cy-22], fill=(60,50,45))
    _s21._sack(d, cx+52, cy-34, 52, "BERAS")
def _flood(d, y=428):
    d.rectangle([0,y,960,540], fill=(70,150,205))
    for i in range(16):
        x = (i*97) % 980-10
        d.arc([x,y+12+(i%3)*24,x+64,y+34+(i%3)*24], 180, 360, fill=(210,240,255), width=4)
def _rain(d, t):
    for i in range(46):
        x = (i*67+int(t*130)) % 960; y = (i*41+int(t*260)) % 400+70
        d.line([(x,y),(x-9,y+24)], fill=(170,215,250), width=3)
def _stall(d, cx, cy, lab):
    d.rectangle([cx-66,cy-6,cx+66,cy+44], fill=(200,160,100), outline=(120,85,45), width=3)
    d.polygon([(cx-78,cy-6),(cx,cy-52),(cx+78,cy-6)], fill=(210,90,70))
    for i in range(5):
        d.ellipse([cx-52+i*26,cy+8,cx-30+i*26,cy+30], fill=(90,190,80) if i%2 else (240,150,60))
    _chip(d, cx, cy+68, lab, (180,90,40), sz=16)
def _school(d, cx, cy):
    _house(d, cx, cy, 1.15, "good")
    _chip(d, cx, cy-84, "SEKOLAH KOTA", (35,120,200), sz=16)
def _fish(d, cx, cy):
    d.polygon([(cx+52,cy),(cx+108,cy-34),(cx+108,cy+34)], fill=(90,180,220))
    d.ellipse([cx-72,cy-38,cx+62,cy+38], fill=(120,205,240), outline=(60,140,190), width=3)
    d.ellipse([cx-46,cy-12,cx-28,cy+6], fill=(30,40,50))
def _sun(d, cx, cy):
    d.ellipse([cx-30,cy-30,cx+30,cy+30], fill=(250,215,80), outline=(230,170,40), width=3)
    for a in range(8):
        d.line([(cx+38*_math.cos(a*.785),cy+38*_math.sin(a*.785)),
                (cx+54*_math.cos(a*.785),cy+54*_math.sin(a*.785))], fill=(240,190,50), width=5)

def _overlay(d, line, t, u):
    """Prop akibat per baris (di belakang/depan aktor diatur pemanggil)."""
    if line == 1:
        _island(d, 240, 178, "VERSI BANSOS", ORANGE); _island(d, 720, 178, "VERSI INFRASTRUKTUR", BLUE)
        d.line([(480,120),(480,240)], fill=(90,70,40), width=8); d.line([(360,150),(600,150)], fill=(90,70,40), width=7)
        _coin(d, 360, 196, 30); _coin(d, 600, 196, 30)
        _arrow(d, 330, 292, 185, 352, ORANGE); _s21._sack(d, 150, 395, 74, "BERAS")
        _arrow(d, 630, 292, 725, 352, BLUE); _road(d, 745, 392, 170)
    elif line == 2:
        _house(d, 180, 205, 1.25, "good"); _house(d, 780, 205, 1.25, "good")
        _chip(d, 180, 132, "RUMAH SAMA", ORANGE, sz=16); _chip(d, 780, 132, "RUMAH SAMA", BLUE, sz=16)
        _s21._sack(d, 140, 350, 66, "BERAS"); _road(d, 820, 350, 180)
        _arrow(d, 400, 300, 250, 330, ORANGE); _arrow(d, 565, 300, 710, 330, BLUE)
    elif line == 4:
        d.pieslice([96,130,216,250], -90, 180, fill=(240,205,90), outline=(150,110,30), width=3)
        d.pieslice([96,130,216,250], 180, 270, fill=(220,220,220), outline=(150,110,30), width=3)
        d.text((156,190), "75%", font=_F(30), fill=(120,85,20), anchor="mm")
        _s21._sack(d, 500, 330, 72, "BERAS"); _s21._sack(d, 570, 345, 62)
        for i in range(5):
            x, y = 610+i*30, 268-int((t*34+i*21) % 84)
            d.ellipse([x,y,x+26,y+38], fill=(255,255,255))
        _chip(d, 715, 300, "DAPUR MENGEPUL", (180,90,40), sz=16)
    elif line == 5:
        _bridge(d, 660, 205); _canal(d, 855, 250); _road(d, 470, 300, 200, broken=True)
        d.polygon([(85,392),(155,392),(138,330),(102,330)], fill=(238,214,150), outline=(150,110,50))
        _xmark(d, 120, 300, 22); _chip(d, 125, 262, "KARUNG KOSONG", (160,120,70), sz=16)
        _chip(d, 660, 118, "JEMBATAN DIBANGUN", BLUE, sz=16)
    elif line == 6:
        _stall(d, 360, 205, "WARUNG RAMAI"); _s21._sack(d, 150, 330, 62, "BERAS")
        d.polygon([(560,452),(920,452),(870,408),(610,408)], fill=(150,115,75))
        _chip(d, 740, 180, "KAPAN SELESAI?", (200,60,40), sz=20)
        _road(d, 740, 300, 220, broken=True)
    elif line == 7:
        _graph(d, 130, 300, 78, "BANSOS", ORANGE); _graph(d, 845, 300, 57, "INFRA", BLUE)
        _house(d, 390, 215, 1.0, "good")
        for x in (600, 700, 800): d.ellipse([x,448,x+120,480], fill=(120,95,60))
        _chip(d, 700, 285, "JALAN BECEK", (130,95,55), sz=17)
    elif line == 9:
        _cal(d, 150, 190, 4, 7, "HABIS 4 HARI"); _sun(d, 855, 150)
        s = 88*(1-0.45*u); _s21._sack(d, 725, 325, int(s), "BANTUAN")
        for i in range(4):
            x = 688+i*26; d.line([(x,368),(x,396)], fill=(80,170,230), width=5)
        _chip(d, 725, 432, "NILAI MENYUSUT", (40,100,160), sz=16)
        _coin(d, 330, 300, 20, "0")
    elif line == 10:
        _motor(d, 855, 405); _chip(d, 835, 300, "DAPAT BANTUAN", (200,50,50), sz=16)
        _chip(d, 150, 292, "NENEK TERLEWAT", (120,100,160), sz=14)
        d.ellipse([560,448,700,482], fill=(112,82,52)); _s21._sack(d, 630, 428, 54)
        _chip(d, 330, 130, "KENAPA TIDAK LEBIH RINGAN?", (200,60,40), sz=17)
    elif line == 11:
        _price(d, 150, 175, "HARGA", up=False); _desa(d, 720, 215, 2, "DESA TERHUBUNG ASPAL")
        for i in range(4):
            d.rectangle([96,300+i*26,300,318+i*26], fill=(95,200,90) if i%2 else (70,170,80))
        _chip(d, 185, 425, "TANAM LEBIH BANYAK", (50,140,80), sz=16)
    elif line == 12:
        _xmark(d, 825, 270, 34); _chip(d, 825, 180, "TENGKULAK DITOLAK", (200,50,40), sz=16)
        _coin(d, 140, 300, 26); _chip(d, 150, 348, "ONGKOS DI KANTONG", (150,110,30), sz=14)
        _chip(d, 600, 150, "KE KOTA →", BLUE, sz=19)
    elif line == 13:
        _price(d, 130, 165, "HARGA", up=True); _graph(d, 330, 310, 37, "BANSOS", (215,70,50))
        _chip(d, 240, 118, "INFLASI 140", (215,45,35), sz=18)
        _desa(d, 655, 220, 3, "3 DESA TERHUBUNG"); _kas(d, 868, 300, 0.75, "KAS BERTAMBAH")
    elif line == 14:
        d.rounded_rectangle([96,140,216,226], 8, fill=(255,255,255), outline=(120,120,120), width=3)
        d.text((156,172), "UTANG", font=_F(24), fill=(200,50,40), anchor="mm")
        d.text((156,202), "PEMERINTAH", font=_F(15), fill=INK, anchor="mm")
        _arrow(d, 230, 185, 330, 185, (50,140,80), 8)
        _bridge(d, 470, 205); _canal(d, 700, 235)
        _s21._sack(d, 815, 355, 62, "PANEN"); _s21._sack(d, 885, 368, 54, "PANEN")
        _chip(d, 850, 285, "PANEN 2x", (50,140,80), sz=18)
    elif line == 15:
        d.line([(300,452),(300,300)], fill=(90,70,40), width=10)
        d.line([(300,300),(368,248)], fill=(200,50,40), width=12)
        d.ellipse([352,232,388,268], fill=(215,45,35))
        _chip(d, 300, 205, "KURANGI BANSOS?", (200,50,40), sz=16)
        _s21._sack(d, 820, 360, 70, "BERAS"); _kas(d, 855, 215, 0.22, "KAS MENIPIS")
        _road(d, 560, 175, 190, broken=True)
    elif line == 16:
        _rain(d, t); _cal(d, 480, 152, 3, 7, "HUJAN 3 MINGGU")
        _road(d, 300, 300, 220, broken=True); _xmark(d, 300, 300, 30)
        _chip(d, 720, 250, "BANJIR JUGA DI SINI", BLUE, sz=16)
    elif line == 17:
        for (x, y, a) in ((545,118,0),(705,82,0),(862,118,0)):
            _s21._truck(d, x, y+70, (50,150,90), "BANTUAN")
        _arrow(d, 600, 240, 665, 320, BLUE); _arrow(d, 720, 215, 720, 320, BLUE); _arrow(d, 845, 240, 780, 320, BLUE)
        _cal(d, 480, 300, 3, 7, "3 HARI PULIH"); _school(d, 855, 345)
        _house(d, 170, 250, 1.1, "old"); _chip(d, 170, 140, "BELAJAR DI GENANGAN", ORANGE, sz=15)
    elif line == 18:
        _s21._sack(d, 330, 350, 52, "BERAS"); _chip(d, 240, 250, "ANTRE LAGI", ORANGE, sz=17)
        _school(d, 720, 225); _coin(d, 845, 300, 26)
        _chip(d, 845, 348, "HARGA ADIL", (50,140,80), sz=16)
    elif line == 19:
        _graph(d, 100, 300, 11, "BANSOS", (215,70,50)); _price(d, 320, 175, "INFLASI 175", up=True)
        _graph(d, 600, 310, 76, "INFRASTRUKTUR", (50,160,80))
        _desa(d, 795, 215, 4, "4 DESA TERHUBUNG"); _kas(d, 855, 345, 1.0, "KAS SURPLUS")
    elif line == 21:
        _stall(d, 560, 215, "PASAR RAMAI"); _school(d, 855, 235)
        _chip(d, 175, 215, "ANTRE TIAP BULAN", ORANGE, sz=16)
        _chip(d, 700, 118, "ANGKUTAN BERTAMBAH", BLUE, sz=16)
    elif line == 22:
        d.rectangle([96,180,300,300], fill=(240,230,210), outline=(150,120,80), width=3)
        for i in range(3): d.line([(106,215+i*32),(290,215+i*32)], fill=(180,150,100), width=6)
        _chip(d, 198, 140, "RAK KOSONG", (200,60,40), sz=17); _clock(d, 400, 190, "MENUNGGU")
        _chip(d, 715, 150, "KEMAS SAYUR → BELAJAR", BLUE, sz=16)
    elif line == 23:
        _house(d, 360, 225, 1.3, "old"); _chip(d, 360, 148, "RUMAH TETAP SAMA", ORANGE, sz=16)
        _coin(d, 230, 330, 20, "0"); _chip(d, 230, 378, "PENGHASILAN HABIS", (200,60,40), sz=15)
        _house(d, 600, 210, 1.2, "good"); _chip(d, 610, 140, "ATAP BARU • DINDING KUAT", BLUE, sz=14)
        _stall(d, 855, 300, "WARUNG TEPI JALAN")
    elif line == 24:
        d.rectangle([0,466,960,540], fill=(112,82,52))
        for i in range(24):
            x, y = (i*83) % 980-10, 462+(i*29) % 58
            d.ellipse([x,y,x+52,y+16], fill=(88,62,38))
        for i, lab in enumerate(("ONGKOS","HARGA MAHAL","WAKTU HILANG")):
            _chip(d, 230+i*250, 150, lab, (240,205,90), fg=(120,85,20), sz=19); _xmark(d, 230+i*250, 205, 24)
        _s21._sack(d, 610, 340, 52, "HASIL")
    elif line == 25:
        _rain(d, t); _house(d, 360, 205, 1.2, "broken")
        _chip(d, 360, 118, "ATAP ROBOH", (200,60,40), sz=17)
        d.arc([96,250,300,390], 180, 360, fill=(80,170,230), width=14)
        _chip(d, 205, 425, "PELABUHAN TERTUTUP", (40,100,160), sz=14)
        _house(d, 150, 300, 0.8, "old"); _chip(d, 315, 305, "DESA TERISOLASI", ORANGE, sz=14)
        _cal(d, 825, 175, 1, 7, "TIBA HARI YANG SAMA")
    elif line == 26:
        _kas(d, 150, 215, 0.08, "KAS NYARIS KOSONG"); _s21._sack(d, 330, 350, 66, "DARURAT")
        _kas(d, 600, 215, 1.0, "KAS SURPLUS"); _house(d, 830, 225, 1.15, "good")
        _chip(d, 830, 130, "ATAP + PELABUHAN DIPERBAIKI", BLUE, sz=14)
        _arrow(d, 665, 215, 760, 225, BLUE)
    elif line == 27:
        _kas(d, 855, 215, -1, "KAS MINUS"); _clock(d, 640, 165, "TERLAMBAT?")
        _s21._sack(d, 855, 380, 48, "BERAS"); _chip(d, 840, 440, "BERKURANG", (200,60,40), sz=16)
        _chip(d, 240, 150, "CEMAS TIAP BULAN", ORANGE, sz=17)
    elif line == 28:
        for i in range(8):
            a = t*1.4+i*0.785
            _coin(d, 480+270*_math.cos(a), 205+58*_math.sin(a), 19)
        _kas(d, 850, 335, 0.85, "KAS BERTAMBAH"); _price(d, 140, 180, "PAJAK", up=None)
        _chip(d, 140, 245, "TIDAK DINAIKKAN", (90,90,90), sz=15)
    elif line == 29:
        d.rounded_rectangle([330,170,430,300], 8, fill=(255,255,255), outline=(120,120,120), width=3)
        d.text((380,215), "MAP", font=_F(24), fill=INK, anchor="mm")
        d.text((380,248), "LAMARAN", font=_F(17), fill=INK, anchor="mm")
        _xmark(d, 380, 300, 30); _house(d, 130, 215, 0.95, "old")
        _chip(d, 240, 130, "DITOLAK DI DESA-DESA", ORANGE, sz=15)
        _house(d, 855, 215, 0.95, "good"); _chip(d, 855, 130, "RUMAH IBU DEKAT", BLUE, sz=15)
        _chip(d, 700, 272, "KOPERASI SAYUR WARGA", (50,140,80), sz=15)
    elif line == 30:
        _graph(d, 130, 310, 12, "BANSOS", (215,70,50)); _kas(d, 365, 285, -1, "KAS MINUS")
        _graph(d, 600, 310, 77, "INFRASTRUKTUR", (50,160,80))
        _desa(d, 795, 210, 4, "4 DESA TERHUBUNG"); _kas(d, 855, 350, 1.0, "KAS HAMPIR 2x")
    elif line == 31:
        _stall(d, 320, 205, "POS BANTUAN"); _s21._sack(d, 320, 335, 62, "BERAS"); _xmark(d, 320, 335, 40)
        _chip(d, 320, 428, "BANTUAN BERHENTI", (200,60,40), sz=14)
        _chip(d, 390, 150, "MENANG TAHUN 1: 78%", (200,170,90), sz=15)
        _road(d, 700, 380, 300); _stall(d, 855, 225, "PASAR IKAN"); _fish(d, 665, 200)
    elif line == 32:
        for i, lab in enumerate(("1 MAKAN HARI INI","2 DITOLONG BERDIRI","3 BERJALAN SENDIRI")):
            _chip(d, 180+i*300, 130, lab, (240,205,90) if int(u*3)==i else (230,230,225), fg=INK, sz=17)
            if i < 2: d.text((330+i*300,130), "→", font=_F(32), fill=INK, anchor="mm")
        d.arc([170,300,300,380], 0, 180, fill=(200,90,60), width=12)
        d.ellipse([185,292,285,322], fill=(255,250,240), outline=(200,90,60), width=3)
        _chip(d, 235, 405, "NASI HARI INI", (180,90,40), sz=15)
        d.line([(390,300),(455,345)], fill=(255,205,160), width=20)
        d.ellipse([438,330,472,364], fill=(255,205,160), outline=(190,140,100), width=3)
        _road(d, 760, 380, 300); _school(d, 855, 240)
    elif line == 33:
        _s21._sack(d, 330, 375, 80, "BERAS"); _s21._sack(d, 255, 400, 66, "BERAS"); _s21._sack(d, 292, 305, 62)
        _chip(d, 212, 180, "BANTUAN SEKARANG", ORANGE, sz=18)
        _road(d, 735, 385, 320); _chip(d, 745, 180, "JALAN SELAMANYA", BLUE, sz=18)
        _arrow(d, 430, 300, 300, 300, ORANGE); _arrow(d, 530, 300, 660, 300, BLUE)
        d.rounded_rectangle([380,452,580,522], 10, fill=(255,255,255), outline=(90,70,40), width=4)
        d.text((480,478), "KOMENTAR:", font=_F(20), fill=INK, anchor="mm")
        d.line([(410,502),(500,502)], fill=(180,180,180), width=4)
        d.polygon([(540,522),(575,470),(592,482),(558,530)], fill=(250,200,60), outline=(150,110,30))

_FRONT = {11: "truk", 12: "truk", 16: "truk_banjir", 18: "van", 21: "van2", 25: "truk_obat"}
def _front(d, line, t, u):
    kind = _FRONT.get(line)
    if line in (16, 17): _flood(d, 452 if line == 17 else 440)
    if not kind: return
    x = -60 + ((u*1.15) % 1.15) * 1020
    if kind == "truk": _s21._truck(d, x, 486, (50,150,90), "SAYUR")
    elif kind == "truk_banjir":
        _s21._truck(d, 300, 470, (200,120,50), "BANTUAN"); _xmark(d, 300, 385, 26)
    elif kind == "van": _s21._van(d, 700, 486, "ANGKUTAN")
    elif kind == "van2":
        _s21._van(d, 640, 486, "ANGKUTAN"); _s21._van(d, 870, 486, "SEKOLAH")
    elif kind == "truk_obat": _s21._truck(d, 720, 486, (40,140,200), "OBAT+MAKANAN")

def _tags(d, mode):
    if mode == "split":
        d.line([(480,64),(480,540)], fill=CREAM, width=6)
        _chip(d, 130, 88, "VERSI BANSOS", ORANGE, sz=18)
        _chip(d, 830, 88, "VERSI INFRASTRUKTUR", BLUE, sz=18)
    elif mode == "L": _chip(d, 130, 88, "VERSI BANSOS", ORANGE, sz=18)
    elif mode == "R": _chip(d, 830, 88, "VERSI INFRASTRUKTUR", BLUE, sz=18)
    elif mode == "both": _chip(d, 480, 88, "1 PULAU YANG SAMA • 2 VERSI", (90,70,40), sz=18)

def _sign_v23(d, text):
    sz = 26
    while sz > 15 and d.textlength(text, font=_F(sz)) > 880: sz -= 1
    f = _F(sz); w = d.textlength(text, font=f) + 38
    d.rounded_rectangle([(960-w)/2, 12, (960+w)/2, 58], 10, fill=CREAM, outline=(70,50,30), width=3)
    d.text((480, 35), text, font=f, fill=INK, anchor="mm")

def draw_scene_v23(line, t=0.0, u=0.55):
    """Adegan samping v23: subjek+aksi+akibat per baris, 960x540."""
    if line in (3, 20):  # papan kebijakan depan + panel konsekuensi (sudah penuh)
        im = _s21.draw_scene(line, t, 0.42)
        d = _ID.Draw(im, "RGBA"); _chip(d, 130, 512, "VERSI BANSOS", ORANGE, sz=18); _chip(d, 830, 512, "VERSI INFRASTRUKTUR", BLUE, sz=18); return im
    loc, sign, mode, actors = CFG_V23[line]
    im = _Image.new("RGB", (960, 540))
    _loc.draw_location(im, loc, t=t, phase=u)
    d = _ID.Draw(im, "RGBA")
    _overlay(d, line, t, u)
    for i, (x, h, mood, action, shirt, flip, prop) in enumerate(actors):
        xx = x + int(40*_math.sin(t*1.1+i*2.1)) if action in ("walk_carry","run_mud","eat_stand_walk") else x
        phase = (u % 1) if line == 32 else (t*0.55+i*0.23) % 1
        _act.draw_character(d, xx, GY, h, mood, action, phase, shirt, (45,60,110),
                            (255,205,160), (42,32,26), flip=flip, prop=prop)
    _front(d, line, t, u)
    _tags(d, mode); _sign_v23(d, sign)
    return im

if __name__ == "__main__":
    import os
    os.makedirs("stills-v23", exist_ok=True)
    thumbs = []
    for line in range(1, 34):
        im = draw_scene_v23(line, line*1.7, 0.55)
        im.save(f"stills-v23/scene{line:02d}.png")
        thumbs.append((line, im.resize((640, 360))))
    sheet = _Image.new("RGB", (3*640, 11*392+44), (25,28,34)); d = _ID.Draw(sheet)
    d.text((16, 22), "WorldBox v23 — audit narasi-adegan 33 baris (stills u=0.55, L3/L20 u=0.42)",
           font=_F(26), fill=(255,255,255), anchor="lm")
    for i, (line, th) in enumerate(thumbs):
        x, y = (i%3)*640, 44+(i//3)*392
        sheet.paste(th, (x, y+32))
        d.text((x+10, y+16), f"L{line} v22:{AUDIT_V22[line]} -> v23:penuh  {CFG_V23.get(line, ('balai',))[0]}",
               font=_F(19), fill=(255,255,255), anchor="lm")
    sheet.save("stills/contact-v23-narasi33.png")
    print("ok", sheet.size, "penuh v22:", sum(1 for v in AUDIT_V22.values() if v=="penuh"),
          "sebagian:", sum(1 for v in AUDIT_V22.values() if v=="sebagian"),
          "salah:", sum(1 for v in AUDIT_V22.values() if v=="salah"))
