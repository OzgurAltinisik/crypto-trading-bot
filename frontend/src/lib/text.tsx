// Every text of the site in Turkish and English. `en` has the type of `tr`: a missing translation does not compile.
import type { ReactNode } from "react"

import { lang } from "@/lib/lang"

const code = (s: string) => <code className="font-mono text-[13px]">{s}</code>
type Section = { h: string; p: ReactNode }
/** What the privacy page depends on: e-mail sign-ups on, the chart of the day on. */
type Site = { email: boolean; daily: boolean }
type ExamText = { title: string; market: string; claim: string; result?: string }

const tr = {
  title: "Kripto Sinyal Paneli",
  loading: "Yükleniyor…",
  computing: "Hesaplanıyor…",
  close: "Dil",
  ago: { now: "az önce", minutes: (n: number) => n + " dk önce", hours: (n: number) => n + " sa önce", days: (n: number) => n + " gün önce" },
  percent: (n: string) => "%" + n,
  errors: {
    offline: "Veriler şu an alınamıyor",
    noBot: "Böyle bir bot yok",
    notHere: "Bu sayfada kullanılamıyor",
    closed: "Bu işlem bu sayfada kapalı",
    invalid: "Geçersiz bilgi",
    // answers of the server, which speaks Turkish: null keeps its own words
    status: (_code: number): string | null => null,
  },

  nav: { bots: "Botlar", chart: "Grafik", backtest: "Backtest", trades: "İşlemler", how: "Nasıl çalışır", exams: "Strateji sınavı", daily: "Günün grafiği", practice: "Alıştırma", alerts: "Bildirim al", back: "Panele dön" },
  status: {
    fromBots: "Botlardan gelen son bilgi: ",
    check: "Motorun son kontrolü: ",
    offline: "Bağlantı yok",
    connecting: "Bağlanıyor…",
    botsRun: "Botlar çalışıyor",
    engineRuns: "Motor çalışıyor",
    last: (ago: string) => "Son bilgi " + ago,
    stopped: (ago: string) => "Motor durdu · " + ago,
    off: "Motor kapalı",
  },

  hero: {
    tags: ["Paper trading · gerçek emir yok", "Binance spot · 4 saatlik mumlar"],
    title: "Trendi takip eden botlar,",
    title2: "şeffaf sonuçlarla.",
    text: "Donchian kanal kırılımı stratejisi BTC, ETH ve SOL'de her 4 saatte bir karar verir; BTC'de ayrıca kendi kendine öğrenen bir model deneniyor. Her işlemde bakiyenin küçük bir kısmı riske edilir. Sinyaller, pozisyonlar ve backtest sonuçları bu panelde herkese açık.",
    look: "Botları incele",
    active: "Aktif bot",
    open: "Açık pozisyon",
    inMarket: "piyasada",
    allCash: "hepsi nakitte bekliyor",
    balance: "Toplam sanal bakiye",
    sinceStart: (pct: string) => pct + " başlangıçtan",
    closed: "Kapanan işlem",
    live: "canlı paper trading",
  },

  tryIt: {
    eyebrow: "sıra sende",
    title: "Kendini dene",
    practice: { title: "Alıştırma", text: "Geçmişten, adı ve tarihi gizli bir grafikte işlem yap. Sonucunu hemen gör, istediğin kadar oyna." },
    daily: { title: "Günün grafiği", text: "Günde tek soru: BTC yarın yükselir mi, düşer mi? Kalabalıkla, AI ile ve yazı turayla yarış." },
  },

  bots: {
    eyebrow: "botlar",
    title: "Hangi botu incelemek istersin?",
    waiting: "Beklemede",
    inTrade: "İşlemde",
    inShort: "Short işlemde",
    past: "Geçmiş test, yıllık",
    since: "2024'ten beri",
    live: "Canlı kâr / zarar",
    virtual: (money: string) => money + " sanal",
    noTrade: "henüz işlem yok",
    openTrade: "Açık işlem",
    closed: "Kapanan işlem",
    winRate: "Kazanma oranı",
    none: "henüz yok",
    lastTrade: "Son işlem",
    risk: "İşlem başına risk",
    allIn: "Tüm bakiye",
    price: (coin: string) => coin + " fiyatı",
    note: "\"Geçmiş test\", botun kuralı 2024'ten beri çalışsaydı yılda ortalama ne getirirdi, onu gösterir; gerçekten kazanılmış para değildir ve gelecek için garanti vermez. \"Canlı\", botun sanal parayla şu ana kadarki sonucudur.",
    strategy: { donchian: "Donchian kırılımı", ema_cross: "EMA kesişimi", btc_ai: "Kendi kendine öğrenen model" } as Record<string, string>,
    // descriptions the server cannot write in both languages
    about: {} as Record<string, string>,
  },

  chart: {
    range: "Zaman aralığı",
    ranges: { 30: "1A", 90: "3A", 180: "6A", 365: "1Y", 730: "2Y" } as Record<number, string>,
    lines: {} as Record<string, string>,
    liveTrade: "Canlı işlem",
    failed: "Grafik yüklenemedi: ",
    note: "Gri oklar backtest: bot o gün çalışsaydı ne yapardı. 1A'ya basınca ya da yakınlaşınca her okun ne olduğu yazar. Grafik yalnızca kapanmış mumları gösterir; sinyaller de mum kapanınca üretilir.",
    openShort: "SHORT AÇ",
    close: "KAPAT",
    buy: "AL",
    sell: "SAT",
    entry: "Giriş",
    stop: "Stop",
    target: "Hedef",
    size: "Büyüklük",
    pnl: "Açık K/Z",
    openPosition: "Açık pozisyon",
    openShortPosition: "Açık short",
  },

  backtest: {
    title: "Geçmişte nasıl performans gösterdi?",
    strategy: "Strateji",
    hold: "Al ve tut",
    failed: "Backtest yüklenemedi: ",
    total: "Getiri",
    holdShort: (pct: string) => "Al-tut " + pct,
    fall: "Max düşüş",
    yearly: "Yıllık",
    compound: "Bileşik getiri",
    trades: "İşlem",
    wins: (pct: string) => "Kazanma " + pct,
    size: "Ort. pozisyon",
    exposure: (pct: string) => "Piyasada " + pct,
    note: "Aynı strateji ve aynı risk ayarıyla geçmiş veride. Komisyon dahil, kayma hariç. Geçmiş performans gelecek için garanti değildir.",
  },

  signals: {
    eyebrow: "canlı",
    title: "Son sinyaller",
    acted: "işleme girdi",
    skipped: "uygulanmadı",
    empty: "Henüz canlı sinyal yok. Motor her mum kapandığında kontrol eder; 4 saatlik botlarda sinyal genelde birkaç günde bir gelir.",
    fromBacktest: "backtest'teki son işlemler",
  },

  trades: {
    allBots: "paper trading · tüm botlar",
    last50: (bot: string) => `backtest · ${bot} · son 50 işlem`,
    title: "İşlem geçmişi",
    onlySelected: "Sadece seçili bot",
    source: "İşlem kaynağı",
    live: "Canlı",
    emptyLive: "Henüz kapanmış canlı işlem yok. Botun geçmişte nasıl işlem yaptığını görmek için Backtest sekmesine bak.",
    emptyBacktest: "Bu bot için backtest işlemi yok.",
    head: ["Bot", "Yön", "Giriş", "Çıkış", "Giriş $", "Çıkış $", "Boyut", "K/Z", "Sebep"],
    reasons: {
      "STOP-LOSS": "Stop-loss",
      "TAKE-PROFIT": "Hedef",
      "SELL SIGNAL": "Satış sinyali",
      "BREAKEVEN STOP": "Başabaş stop",
      "TRAILING STOP": "İz süren stop",
      "DAILY CANDLE": "Günlük mum döndü",
      "TIME LIMIT": "60 gün doldu",
    } as Record<string, string>,
  },

  how: {
    team: ["Sen · panelde", "Arkadaş · BTC grafiğinde", "Arkadaş · ETH'yi izliyor", "Arkadaş · backtest'e bakıyor", "Arkadaş · çevrimdışı"],
    tag: "Nasıl çalışır",
    title: "Tek motor,\n*herkes için* aynı veri",
    open: { title: "Herkese açık panel", description: "Linki açan herkes aynı sinyalleri, açık pozisyonları ve sonuçları görür. Kimse ayar değiştiremez." },
    record: { title: "Her karar kayıt altında", description: "Motor her mum kapandığında karar verir. Her sinyal ve işlem veritabanına yazılır, Telegram'a bildirilir.", label: "İŞLEM #" },
    services: {
      title: "Bağlı servisler",
      description: "Binance'ten canlı fiyat, Telegram bildirimleri, SQLite kayıt ve bu panel. API anahtarı gerekmez, emir gönderilmez.",
      panel: "Panel",
      syncing: "senkron · ",
      idle: "4 bağlı",
    },
    tested: {
      title: "Backtest ile sınandı",
      description: (bot: string) => `${bot} botunun 2024'ten bu yana aylık bakiyesi, gerçek geçmiş veriyle. Tahmin değildir; geçmiş performans gelecek için garanti değildir.`,
      month: "ay ",
    },
  },

  footer: { text: "Tüm işlemler sanal bakiyeyle yapılır, gerçek emir gönderilmez. Yatırım tavsiyesi değildir.", privacy: "Aydınlatma metni" },
  locked: { title: "Davet linki gerekli", text: "Bu panel sadece davet linkiyle açılır. Linki paylaşan kişiden yeni bir link iste." },

  alerts: {
    eyebrow: "bildirim",
    title: "Bot işleme girince haberin olsun",
    titleTelegram: "Bot işleme girince Telegram'dan haberin olsun",
    whichBots: "Hangi botlar?",
    when: "Ne zaman haber verelim?",
    all: ["Alım + satım", "Pozisyon açılınca ve kapanınca"],
    entry: ["Sadece alımlar", "Sadece bot işleme girince"],
    pickBot: "En az bir bot seç.",
    pickConsent: "Devam etmek için aydınlatma metnini onayla.",
    sent: null as string | null, // the server's own words
    byMail: "E-posta ile",
    byMailText: "Hesap yok, şifre yok. Onay linkine tıklarsın, istediğin zaman tek tıkla çıkarsın.",
    almost: "Neredeyse tamam!",
    another: "Başka bir adres ekle",
    address: "E-posta adresin",
    placeholder: "ornek@gmail.com",
    consent: (link: (s: string) => ReactNode): ReactNode => (
      <>E-posta adresimin sadece bot bildirimleri için kullanılacağını belirten {link("aydınlatma metnini")} okudum. Bildirimler yatırım tavsiyesi değildir.</>
    ),
    mailOff: "E-posta bildirimleri şu an kapalı. Telegram ile abone olabilirsin.",
    sending: "Gönderiliyor…",
    turnOn: "Bildirimleri aç",
    byTelegram: "Telegram ile",
    byTelegramText: "Anında gelir, e-posta gerekmez.",
    step1: "Botu aç:",
    step2: "Yaz:",
    or: "ya da",
    step3: (a: ReactNode, b: ReactNode): ReactNode => (
      <>
        Sadece alımlar için sona {a} ekle; durdurmak için {b}
      </>
    ),
    openTelegram: "Telegram'da aç",
    soon: "Telegram botu yakında.",
    noForm: "Hesap yok, form yok.",
    telegramText: (stop: ReactNode): ReactNode => (
      <>
        Telegram botunu aç, takip etmek istediğin coini yaz. Bot işleme girdiği an telefonuna bildirim gelir. İstediğin zaman {stop} yazıp durdurursun.
      </>
    ),
    openBot: (name: string) => `@${name} botunu aç`,
    stored: "Sadece Telegram sohbet kimliğin ve tercihlerin saklanır.",
    noAdvice: "Bildirimler yatırım tavsiyesi değildir.",
    commandsTitle: "komutlar",
    words: { btc: "/abone btc", all: "/abone hepsi", entry: "alim", stop: "/iptal" },
    commands: [
      ["/abone btc", "BTC botu işleme girince ve çıkınca haber ver"],
      ["/abone ai", "Kendi kendine öğrenen modelin işlemlerini al"],
      ["/abone hepsi", "Bütün botlardan haber al"],
      ["/abone eth alim", "Sadece alımlarda haber ver"],
      ["/durum btc", "BTC botu şu an ne durumda?"],
      ["/durum", "Bütün botların durumu"],
      ["/iptal btc · /iptal", "Bir botu ya da hepsini durdur"],
      ["/dil en", "Mesajları İngilizce al (/dil tr: Türkçe)"],
    ] as [string, string][],
  },

  manage: {
    eyebrow: "bildirim tercihleri",
    title: "Aboneliğin",
    confirmed: "Aboneliğin onaylandı.",
    confirmedText: "Seçtiğin bot işleme girdiğinde sana e-posta göndereceğiz.",
    missing: "Bu link geçersiz ya da abonelik silinmiş.",
    missingText: (link: (s: string) => ReactNode): ReactNode => <>Tekrar abone olmak için {link("ana sayfadaki formu")} kullan.</>,
    left: "Abonelikten çıktın.",
    leftText: "Adresin silindi; artık bildirim gelmeyecek.",
    ask: "Abonelikten çıkmak istiyor musun?",
    askText: (address: ReactNode): ReactNode => <>{address} adresine hiçbir bildirim gitmez ve adresin silinir.</>,
    yes: "Evet, abonelikten çık",
    no: "Vazgeç, tercihlerimi değiştireyim",
    mail: "E-posta",
    unconfirmed: "Henüz onaylanmadı, maildeki linke tıkla",
    saved: "Kaydedildi",
    save: "Tercihleri kaydet",
    leave: "Abonelikten çık",
  },

  exams: {
    title: "Strateji sınavı",
    title2: "videodan sonra ne yaptı?",
    text: "Geçmişte en iyi çıkan ayar her zaman güzel görünür. Asıl sınav, kural yayınlandıktan sonra başlar. Videolarda anlatılan stratejileri aynı kurallarla yeniden kurup iki döneme ayırıyoruz: videoya kadar ve videodan sonra.",
    verdict: { failed: "Tutmadı", held: "Tuttu", running: "Sınav sürüyor", unclear: "Belirsiz" },
    published: "Video yayınlandı",
    aria: (title: string, until: string, since: string) => `${title}: 1.000 dolar videoya kadar ${until}, videodan sonraki 1.000 dolar ${since} oldu`,
    until: "videoya kadar, 1.000 $",
    untilSub: "Haziran 2018'den beri",
    since: "videodan sonra, 1.000 $",
    hold: "aynı sürede BTC'yi tutmak",
    fall: (pct: string) => "En büyük düşüş " + pct,
    strategy: "Strateji",
    holdLine: "BTC'yi tutmak",
    note: (when: string) => `Komisyon dahil. Son mum ${when}. Dikey eksen logaritmik.`,
    failed: "Yüklenemedi: ",
    foot: "Kuralları videolardan biz çıkardık, yorum farkı olabilir. Buradaki sonuçlar yatırım tavsiyesi değildir. 180 günden yeni videolar için karar verilmez.",
    texts: {} as Record<string, ExamText>, // the server's own words (cryptobot/exams.py)
  },

  practice: {
    title: "Alıştırma",
    title2: "Geçmişten bir grafik, bir işlem.",
    text: "Coinin adını ve tarihi bilmeden işlem yap, sonucunu hemen gör. Para yok, üyelik yok. Yazı tura atan birinden daha iyi misin?",
    candles: "Mum süresi",
    views: { "4h": "4 saat", "1d": "1 gün" },
    tools: { line: "Yatay çizgi", trend: "Eğik çizgi", fib: "Fibonacci", last: "Seçili ya da son çizimi sil", all: "Bütün çizimleri sil" },
    levels: { entry: "Giriş", stop: "Stop", target: "Hedef" },
    dayShort: (n: number) => (n > 0 ? "+" : n < 0 ? "−" : "") + Math.abs(n) + "g",
    ask: "Ne yaparsın?",
    askText: "En sağdaki mum şu an. Coin ve tarih gizli, fiyat ölçeği değiştirildi. İstersen önce çizgilerini çiz.",
    ways: { long: "Long", short: "Short" },
    wait: "1 mum bekle (4 saat)",
    skip: "Geç, başka grafik",
    orderTitle: (way: string) => way + " işlem",
    drag: "Stop ve hedef çizgilerini sürükle ya da rakam yaz.",
    ratio: (far: string, times: string) => `Stop ${far} uzakta. Hedef, stopun ${times} katı.`,
    wrongLong: "Long işlemde stop girişin altında, hedef üstünde olmalı.",
    wrongShort: "Short işlemde stop girişin üstünde, hedef altında olmalı.",
    cancel: "Vazgeç",
    enter: "İşleme gir",
    running: (way: string) => way.toLowerCase() + " işlem sürüyor",
    justNow: "Az önce girdin. 1R, stopta kaybedeceğin para.",
    since: (time: string) => `Gireli ${time} oldu.`,
    play: "Sonuna kadar oynat",
    pause: "Durdur",
    one: "1 mum ilerlet",
    close: "Şimdi kapat",
    over: "işlem bitti",
    why: { target: "Hedefe ulaştı.", stop: "Stop oldu.", time: "30 günde bitmedi, o anki fiyattan kapandı.", closed: "Kendin kapattın." },
    lasted: (time: string) => `${time} sürdü.`,
    hours: (n: number) => n + " saat",
    days: (n: number) => n + " gün",
    reveal: (coin: string, date: string, price: string) => `Bu grafik ${coin} idi. Giriş: ${date}, ${price}.`,
    tossHere: (r: string) => `Aynı anda yazı tura atan: ortalama ${r}.`,
    exit: "Çıkış",
    next: "Sıradaki grafik",
    failed: "Grafik alınamadı. İnternetini kontrol et.",
    again: "Tekrar dene",
    scoreEyebrow: "karne",
    score: "Nasıl gidiyorsun?",
    balance: "Sanal kasan",
    balanceSub: (start: string) => start + " ile başladın",
    trades: "İşlem",
    ofEnough: (n: number) => `yorum için en az ${n}`,
    wins: "Kazanma",
    winsOf: (wins: number, all: number) => (all ? `${all} işlemde ${wins}` : "henüz işlem yok"),
    mean: "İşlem başına",
    toss: (r: string) => "yazı tura " + r,
    tossNone: "yazı turayla karşılaştırılır",
    verdict: {
      early: (n: number) => `${n} işlem daha yap, sonra sonucunun şansla açıklanıp açıklanamayacağını yazarız.`,
      better: "Yazı turadan belirgin biçimde iyisin. Bunu şansla açıklamak zor, ama emin olmak için devam et.",
      worse: "Yazı turadan belirgin biçimde kötüsün. Stopların çok dar ya da hedeflerin çok uzak olabilir.",
      luck: "Yazı turadan farkın henüz şansla açıklanabilir. Daha çok işlem gerekir.",
    },
    reset: "Karneyi sıfırla",
    resetAsk: "Bütün işlemlerin silinsin mi? Bu geri alınamaz.",
    foot: "Mumlar Binance'in geçmiş verisidir. Her işlemde sanal kasanın %1'i riske girer, sonuçtan %0,1 masraf düşülür. Aynı mumda hem stop hem hedef varsa 1 dakikalık mumlara bakılır. Sonuçların yalnız kendi tarayıcında durur. Bu bir alıştırmadır, yatırım tavsiyesi değildir; geçmişte işe yarayan gelecekte yaramayabilir.",
  },

  forecast: {
    title: "Günün grafiği",
    title2: "Yazı turayı yenebilir misin?",
    text: "Her gün herkese aynı soru: BTC önümüzdeki gün yükselir mi, düşer mi? Cevabı henüz kimse bilmiyor. Kendi isabetini kalabalıkla, botlarımızdan BTC AI ile ve yazı turayla karşılaştır.",
    note: "BTC/USDT, 4 saatlik mumlar. Saatler senin saatinle.",
    window: (from: string, to: string) => `${from} – ${to}`,
    closesIn: (h: number, m: number) => `Oylama ${h ? h + " sa " : ""}${m} dk sonra kapanır`,
    question: "Bu 24 saatte BTC yükselir mi, düşer mi?",
    ways: { u: "Yukarı", d: "Aşağı" },
    hidden: "Cevap verince kalabalığın ve AI'ın cevabı açılır. Cevabın sonradan değişmez.",
    voted: (when: string) => `Cevabın kaydedildi. Sonuç zamanı: ${when}.`,
    crowd: "Kalabalık",
    ai: "BTC AI",
    you: "Sen",
    coin: "Yazı tura",
    voters: (n: number) => `${n} kişi oy verdi`,
    aiSays: {
      long: "Şu an yükselişe oynuyor (long).",
      short: "Şu an düşüşe oynuyor (short).",
      none: "Şu an beklemede, bir yön seçmedi.",
      unknown: "Şu an bilgi gelmiyor.",
    },
    share: "Paylaş",
    copied: "Kopyalandı",
    shareText: (way: string) => `Günün grafiği: BTC'nin önümüzdeki günü için "${way}" dedim. Sen ne diyorsun?`,
    yesterday: "Dünkü sorunun 24 saati sürüyor, şu an:",
    youSaid: "Cevabın:",
    holds: "şimdilik tutuyor",
    fails: "şimdilik tutmuyor",
    missed: "Dün cevap vermedin",
    scoreEyebrow: "karne",
    score: "Kim ne kadar bildi?",
    expected: "beklenen",
    of: (right: number, all: number) => `${all} cevapta ${right} doğru`,
    noAnswer: "cevap yok",
    right: "bildi",
    wrong: "bilemedi",
    few: (n: number) => (n ? `Şu an ${n} sonuçlanmış cevabın var, 5'ten sonra şans payını da yazarız.` : "Sonuçlanmış cevabın yok. İlk sonucun, oylama kapandıktan bir gün sonra gelir."),
    luck: (n: number) => `1.000 kişi yazı tura atsaydı ${n < 1 ? "1'den azı" : `yaklaşık ${n} tanesi`} en az senin kadar bilirdi.`,
    streak: (n: number) => `Üst üste ${n} kez bildin.`,
    pastEyebrow: "son sorular",
    past: "Ne oldu?",
    day: "Başladığı gün",
    move: "BTC",
    foot: (n: number) => `Kalabalık, en az ${n} kişinin oy verdiği günlerde sayılır. Sonuç Binance'in günlük mumundan okunur (UTC gün başı ve sonu). Bu bir oyundur; para ve ödül yoktur, yatırım tavsiyesi değildir.`,
    noChart: "Grafik şu an alınamıyor, birazdan yeniden denenir.",
    errors: {
      over: "Bu soru kapandı. Yeni soru için sayfayı yenile.",
      many: "Bu internet bağlantısından çok fazla istek geldi. Biraz sonra yine dene.",
      offline: "Cevabın şu an kaydedilemedi. Biraz sonra tekrar dene.",
    },
  },

  privacy: {
    eyebrow: "kvkk",
    title: "Aydınlatma metni",
    law: "6698 sayılı Kişisel Verilerin Korunması Kanunu kapsamında",
    contact: "Diğer talepler için:",
    sections: (s: Site): Section[] => [
      {
        h: "Hangi veriyi topluyoruz?",
        p: (
          <>
            Telegram botuna abone olursan ya da dil seçersen <b>Telegram sohbet kimliğini</b> (bir numara), seçtiğin botları, bildirim türünü ve dili saklarız.
            {s.email && " E-posta ile kaydolursan e-posta adresini de saklarız."} Adını, telefon numaranı, konumunu ya da ödeme bilgisini almayız. Sitede reklam
            veya takip çerezi yoktur; sitede seçtiğin dil ve alıştırma sonuçların yalnız kendi tarayıcında saklanır. Sayfa Vercel'in
            sunucularından gelir; açılınca tarayıcın yazı tipleri için Google'a, fiyatlar için Binance'e bağlanır. Bu üçü, her sitede olduğu gibi, internet
            adresini görür.
          </>
        ),
      },
      {
        h: "Ne için kullanıyoruz?",
        p: "Sadece seçtiğin botlar işleme girdiğinde ya da çıktığında sana bildirim göndermek ve aboneliğini yönetmen için. Adresini kimseyle paylaşmayız, satmayız, reklam için kullanmayız.",
      },
      ...(s.daily
        ? [
            {
              h: "Günün grafiği oyunu",
              p: "Oy verirsen tarayıcın rastgele bir numara üretir ve oylarını kendinde saklar. Oyunla birlikte bu numara da bize gelir; numaranın kendisini değil, yalnız geri çevrilemeyen bir özetini saklarız ve adını bilmeyiz. Tek bir bağlantı toplamı değiştirmesin diye internet adresinin özeti yaklaşık bir gün tutulur. Son oyundan 180 gün sonra kaydın silinir, geriye yalnız toplam oy sayıları kalır. Kayıtlar Upstash'in sunucularında durur. Tarayıcının site verilerini silersen numaran da silinir.",
            },
          ]
        : []),
      {
        h: "Hukuki sebep",
        p: (
          <>
            Açık rızan (KVKK m. 5/1). Rızanı botta {code("/abone")} yazarak{s.email && " ya da e-postadaki onay linkine tıklayarak"} verirsin; {code("/iptal")} ile
            istediğin an geri alırsın.
          </>
        ),
      },
      {
        h: "Ne kadar saklıyoruz?",
        p: (
          <>
            Abone olduğun sürece. {code("/iptal")} yazdığında kaydın hemen silinir. Botu engellersen ya da gruptan çıkarırsan bir sonraki bildirim
            gönderilemeyince silinir. Yalnız dil seçtiysen o seçim {code("/iptal")} yazana kadar kalır. Gönderilmiş bildirim kayıtları 30 gün sonra otomatik
            silinir. Kaybolmasın diye her gün yedek alırız; silinen kayıt yedeklerde yaklaşık 14 gün daha kalır, sonra yedekler de silinir. Bulut klasörünün çöp kutusu silinen yedeği bir ay kadar daha tutabilir.
          </>
        ),
      },
      {
        h: "Veriler nerede?",
        p: `Botların çalıştığı makinede saklanır (şu an Almanya'daki bir sunucu), bu siteye konmaz. Günlük yedeğin bir kopyası site sahibinin bilgisayarında ve bulut klasöründe durur. Bildirimler Telegram üzerinden iletilir${s.email ? ", e-postalar bir e-posta gönderim hizmeti aracılığıyla" : ""}; bu yurt dışına aktarım açık rızan kapsamındadır.`,
      },
      {
        h: "Hakların",
        p: (
          <>
            KVKK m. 11 kapsamında verilerine erişme, düzeltme ve silinmesini isteme hakkın var. Botta {code("/aboneliklerim")} ile kayıtlı bilgini görebilir,{" "}
            {code("/iptal")} ile silebilirsin.
          </>
        ),
      },
      {
        h: "Önemli",
        p: "Bu site eğitim amaçlıdır. Botlar sanal bakiyeyle işlem yapar (paper trading); gerçek emir gönderilmez. Bildirimler ve sitedeki hiçbir içerik yatırım tavsiyesi değildir.",
      },
    ],
  },
}

const en: typeof tr = {
  title: "Kripto Sinyal · crypto signal bots",
  loading: "Loading…",
  computing: "Calculating…",
  close: "Language",
  ago: { now: "just now", minutes: (n) => n + " min ago", hours: (n) => n + (n === 1 ? " hour ago" : " hours ago"), days: (n) => n + (n === 1 ? " day ago" : " days ago") },
  percent: (n) => n + "%",
  errors: {
    offline: "The data can't be loaded right now",
    noBot: "There is no such bot",
    notHere: "Not available on this page",
    closed: "This is switched off on this page",
    invalid: "Invalid input",
    status: (c) =>
      c === 404 ? "Subscription not found" : c === 422 ? "Please check what you entered." : c === 429 ? "Too many tries. Please wait a little and try again." : "Something went wrong. Please try again later.",
  },

  nav: { bots: "Bots", chart: "Chart", backtest: "Backtest", trades: "Trades", how: "How it works", exams: "Strategy exam", daily: "Chart of the day", practice: "Practice", alerts: "Get alerts", back: "Back to the dashboard" },
  status: {
    fromBots: "Last update from the bots: ",
    check: "Last check of the engine: ",
    offline: "No connection",
    connecting: "Connecting…",
    botsRun: "Bots running",
    engineRuns: "Engine running",
    last: (ago) => "Last update " + ago,
    stopped: (ago) => "Engine stopped · " + ago,
    off: "Engine off",
  },

  hero: {
    tags: ["Paper trading · no real orders", "Binance spot · 4-hour candles"],
    title: "Bots that follow the trend,",
    title2: "with open results.",
    text: "A Donchian channel breakout strategy decides every 4 hours on BTC, ETH and SOL, and a self-learning model is on trial on BTC. Each trade risks a small part of the balance. Signals, positions and backtest results are open to everyone here.",
    look: "See the bots",
    active: "Active bots",
    open: "Open positions",
    inMarket: "in the market",
    allCash: "all waiting in cash",
    balance: "Total virtual balance",
    sinceStart: (pct) => pct + " since the start",
    closed: "Closed trades",
    live: "live paper trading",
  },

  tryIt: {
    eyebrow: "your turn",
    title: "Try it yourself",
    practice: { title: "Practice", text: "Trade a chart from the past with its name and date hidden. See the result at once, play as often as you like." },
    daily: { title: "Chart of the day", text: "One question a day: will BTC rise or fall tomorrow? Compete with the crowd, the AI and a coin toss." },
  },

  bots: {
    eyebrow: "bots",
    title: "Which bot do you want to look at?",
    waiting: "Waiting",
    inTrade: "In a trade",
    inShort: "In a short",
    past: "Backtest, per year",
    since: "since 2024",
    live: "Live profit / loss",
    virtual: (money) => money + " virtual",
    noTrade: "no trade yet",
    openTrade: "Open trade",
    closed: "Closed trades",
    winRate: "Win rate",
    none: "none yet",
    lastTrade: "Last trade",
    risk: "Risk per trade",
    allIn: "Full balance",
    price: (coin) => coin + " price",
    note: "\"Backtest\" shows what the bot's rule would have made per year on average had it run since 2024. It is not money that was really earned, and no promise for the future. \"Live\" is the bot's result so far with virtual money.",
    strategy: { donchian: "Donchian breakout", ema_cross: "EMA crossover", btc_ai: "Self-learning model" },
    about: { btc_ai: "Self-learning model · long and short · stop ATR×2 · leaves when the daily candle turns · on trial" },
  },

  chart: {
    range: "Time range",
    ranges: { 30: "1M", 90: "3M", 180: "6M", 365: "1Y", 730: "2Y" },
    lines: { "EMA hızlı": "Fast EMA", "EMA yavaş": "Slow EMA", "EMA trend": "Trend EMA", "Kanal üst": "Channel top", "Kanal alt": "Channel bottom" },
    liveTrade: "Live trade",
    failed: "The chart could not be loaded: ",
    note: "Grey arrows are the backtest: what the bot would have done had it been running. Press 1M or zoom in to see what each arrow means. The chart shows closed candles only, and signals come when a candle closes.",
    openShort: "OPEN SHORT",
    close: "CLOSE",
    buy: "BUY",
    sell: "SELL",
    entry: "Entry",
    stop: "Stop",
    target: "Target",
    size: "Size",
    pnl: "Open P/L",
    openPosition: "Open position",
    openShortPosition: "Open short",
  },

  backtest: {
    title: "How did it do in the past?",
    strategy: "Strategy",
    hold: "Buy and hold",
    failed: "The backtest could not be loaded: ",
    total: "Return",
    holdShort: (pct) => "Holding " + pct,
    fall: "Max drawdown",
    yearly: "Per year",
    compound: "Compounded",
    trades: "Trades",
    wins: (pct) => "Won " + pct,
    size: "Avg. position",
    exposure: (pct) => "In market " + pct,
    note: "Same strategy and same risk setting on past data. Fees included, slippage not. Past performance is no guarantee for the future.",
  },

  signals: {
    eyebrow: "live",
    title: "Latest signals",
    acted: "traded",
    skipped: "not traded",
    empty: "No live signal yet. The engine checks at every candle close; bots on 4-hour candles usually get a signal every few days.",
    fromBacktest: "latest trades in the backtest",
  },

  trades: {
    allBots: "paper trading · all bots",
    last50: (bot) => `backtest · ${bot} · last 50 trades`,
    title: "Trade history",
    onlySelected: "Selected bot only",
    source: "Source of the trades",
    live: "Live",
    emptyLive: "No live trade has closed yet. See the Backtest tab for how the bot traded in the past.",
    emptyBacktest: "This bot has no backtest trades.",
    head: ["Bot", "Side", "Entry", "Exit", "Entry $", "Exit $", "Size", "P/L", "Reason"],
    reasons: {
      "STOP-LOSS": "Stop loss",
      "TAKE-PROFIT": "Target",
      "SELL SIGNAL": "Sell signal",
      "BREAKEVEN STOP": "Break-even stop",
      "TRAILING STOP": "Trailing stop",
      "DAILY CANDLE": "Daily candle turned",
      "TIME LIMIT": "60 days were up",
    },
  },

  how: {
    team: ["You · on the dashboard", "Friend · at the BTC chart", "Friend · watching ETH", "Friend · reading the backtest", "Friend · offline"],
    tag: "How it works",
    title: "One engine,\n*the same data* for everyone",
    open: { title: "Open to everyone", description: "Everyone with the link sees the same signals, open positions and results. Nobody can change a setting." },
    record: { title: "Every decision is on record", description: "The engine decides at every candle close. Each signal and trade goes into the database and out to Telegram.", label: "TRADE #" },
    services: {
      title: "Connected services",
      description: "Live prices from Binance, Telegram alerts, SQLite records and this dashboard. No API key needed, no orders sent.",
      panel: "Dashboard",
      syncing: "syncing · ",
      idle: "4 connected",
    },
    tested: {
      title: "Tested on the past",
      description: (bot) => `Monthly balance of the ${bot} bot since 2024, on real past data. Not a forecast; past performance is no guarantee for the future.`,
      month: "month ",
    },
  },

  footer: { text: "All trades use a virtual balance, no real orders are sent. Not investment advice.", privacy: "Privacy notice" },
  locked: { title: "Invite link needed", text: "This dashboard opens only with an invite link. Ask the person who shared it for a new one." },

  alerts: {
    eyebrow: "alerts",
    title: "Hear about it when a bot trades",
    titleTelegram: "Get a Telegram message when a bot trades",
    whichBots: "Which bots?",
    when: "When should we tell you?",
    all: ["Entries and exits", "When a position opens and closes"],
    entry: ["Entries only", "Only when a bot enters a trade"],
    pickBot: "Pick at least one bot.",
    pickConsent: "Please accept the privacy notice to go on.",
    sent: "We sent you a confirmation e-mail. Please check your inbox and spam folder.",
    byMail: "By e-mail",
    byMailText: "No account, no password. You confirm with a link and leave with one click whenever you like.",
    almost: "Almost done!",
    another: "Add another address",
    address: "Your e-mail address",
    placeholder: "name@example.com",
    consent: (link) => <>I have read the {link("privacy notice")}, which says that my address is used for bot alerts only. Alerts are not investment advice.</>,
    mailOff: "E-mail alerts are switched off right now. You can subscribe on Telegram.",
    sending: "Sending…",
    turnOn: "Turn on alerts",
    byTelegram: "On Telegram",
    byTelegramText: "Arrives at once, no e-mail needed.",
    step1: "Open the bot:",
    step2: "Write:",
    or: "or",
    step3: (a, b) => (
      <>
        Add {a} at the end for entries only; stop with {b}
      </>
    ),
    openTelegram: "Open in Telegram",
    soon: "The Telegram bot is coming soon.",
    noForm: "No account, no form.",
    telegramText: (stop) => <>Open the Telegram bot and write the coin you want to follow. You get a message as soon as the bot enters a trade. Write {stop} whenever you want it to stop.</>,
    openBot: (name) => `Open @${name}`,
    stored: "Only your Telegram chat id and your choices are stored.",
    noAdvice: "Alerts are not investment advice.",
    commandsTitle: "commands",
    words: { btc: "/subscribe btc", all: "/subscribe all", entry: "entry", stop: "/unsubscribe" },
    commands: [
      ["/subscribe btc", "Tell me when the BTC bot enters or leaves a trade"],
      ["/subscribe ai", "Follow the self-learning model"],
      ["/subscribe all", "Follow every bot"],
      ["/subscribe eth entry", "Entries only"],
      ["/status btc", "What is the BTC bot doing now?"],
      ["/status", "State of all bots"],
      ["/unsubscribe btc · /unsubscribe", "Stop one bot or all of them"],
      ["/lang tr", "Get the messages in Turkish (/lang en: English)"],
    ],
  },

  manage: {
    eyebrow: "alert settings",
    title: "Your subscription",
    confirmed: "Your subscription is confirmed.",
    confirmedText: "We will e-mail you when a bot you picked enters a trade.",
    missing: "This link is not valid, or the subscription was deleted.",
    missingText: (link) => <>Use {link("the form on the main page")} to subscribe again.</>,
    left: "You have unsubscribed.",
    leftText: "Your address was deleted and you will get no more alerts.",
    ask: "Do you want to unsubscribe?",
    askText: (address) => <>{address} will get no more alerts, and the address will be deleted.</>,
    yes: "Yes, unsubscribe",
    no: "No, let me change my settings",
    mail: "E-mail",
    unconfirmed: "Not confirmed yet, click the link in the e-mail",
    saved: "Saved",
    save: "Save settings",
    leave: "Unsubscribe",
  },

  exams: {
    title: "Strategy exam",
    title2: "what did it do after the video?",
    text: "The setting that did best in the past always looks good. The real exam starts once the rule is public. We rebuild strategies from videos with the same rules and split them in two: up to the video, and after it.",
    verdict: { failed: "Did not hold", held: "Held", running: "Still running", unclear: "Unclear" },
    published: "Video published",
    aria: (title, until, since) => `${title}: 1,000 dollars became ${until} up to the video, and 1,000 dollars became ${since} after it`,
    until: "up to the video, $1,000",
    untilSub: "since June 2018",
    since: "after the video, $1,000",
    hold: "holding BTC meanwhile",
    fall: (pct) => "Largest fall " + pct,
    strategy: "Strategy",
    holdLine: "Holding BTC",
    note: (when) => `Fees included. Last candle ${when}. Logarithmic scale.`,
    failed: "Could not be loaded: ",
    foot: "We took the rules from the videos ourselves, so our reading may differ. These results are not investment advice. Videos younger than 180 days get no verdict.",
    texts: {
      chandelier: {
        title: "Chandelier Exit",
        market: "BTC, 4-hour, long only",
        claim: "The stop trails 5 ATR below the highest close of the last 20 candles. In the video's test the money grows about 25-fold.",
      },
      "trailing-10": {
        title: "Stop trailing 10% behind",
        market: "BTC, daily, long only",
        claim: "Buy at the highest close of a month, sell when it falls 10% from the best close. The best of 38 distances tried in the video: $10,000 became $118,414 since 2018.",
      },
      "open-interest": {
        title: "Open interest patterns",
        market: "BTC, 4-hour",
        claim: "Stop hunt, trap and breakout patterns; the title says \"win rate 90%\".",
        result: "Seen 212 times between September 2020 and December 2026. Price stood where the pattern pointed 3 days later in 35% to 49% of cases. The video gives no thresholds, so we chose them.",
      },
      "ema-alma-adx": {
        title: "EMA 12/26 + ALMA + ADX",
        market: "Bybit, many coins",
        claim: "First on the list with +218%. The list sorts the coins and time frames tried by profit.",
        result: "The indicator's code is closed and we could not reproduce the result. Our close copies ended between -51% and +24% after the video, depending on the reading.",
      },
    },
  },

  practice: {
    title: "Practice",
    title2: "One chart from the past, one trade.",
    text: "Trade without knowing the coin or the date and see at once how it went. No money, no sign-up. Are you better than someone who tosses a coin?",
    candles: "Candle length",
    views: { "4h": "4 hours", "1d": "1 day" },
    tools: { line: "Horizontal line", trend: "Trend line", fib: "Fibonacci", last: "Delete the selected or last drawing", all: "Delete all drawings" },
    levels: { entry: "Entry", stop: "Stop", target: "Target" },
    dayShort: (n) => (n > 0 ? "+" : n < 0 ? "−" : "") + Math.abs(n) + "d",
    ask: "What do you do?",
    askText: "The last candle on the right is now. Coin and date are hidden and the price scale is changed. Draw your lines first if you like.",
    ways: { long: "Long", short: "Short" },
    wait: "Wait 1 candle (4 hours)",
    skip: "Skip, another chart",
    orderTitle: (way) => way + " trade",
    drag: "Drag the stop and target lines or type the prices.",
    ratio: (far, times) => `Stop ${far} away. The target is ${times} times the stop.`,
    wrongLong: "In a long trade the stop lies below the entry and the target above it.",
    wrongShort: "In a short trade the stop lies above the entry and the target below it.",
    cancel: "Cancel",
    enter: "Enter",
    running: (way) => way.toLowerCase() + " trade running",
    justNow: "You have just entered. 1R is what you lose at the stop.",
    since: (time) => `You entered ${time} ago.`,
    play: "Play to the end",
    pause: "Pause",
    one: "Next candle",
    close: "Close now",
    over: "trade over",
    why: { target: "Target reached.", stop: "Stopped out.", time: "Not over after 30 days, closed at that price.", closed: "You closed it yourself." },
    lasted: (time) => `It took ${time}.`,
    hours: (n) => n + " hours",
    days: (n) => n + " days",
    reveal: (coin, date, price) => `This chart was ${coin}. Entry: ${date}, ${price}.`,
    tossHere: (r) => `Someone tossing a coin at that moment: ${r} on average.`,
    exit: "Exit",
    next: "Next chart",
    failed: "The chart could not be loaded. Check your internet connection.",
    again: "Try again",
    scoreEyebrow: "score",
    score: "How are you doing?",
    balance: "Virtual balance",
    balanceSub: (start) => "started with " + start,
    trades: "Trades",
    ofEnough: (n) => `at least ${n} for a verdict`,
    wins: "Won",
    winsOf: (wins, all) => (all ? `${wins} of ${all}` : "no trade yet"),
    mean: "Per trade",
    toss: (r) => "coin toss " + r,
    tossNone: "compared with a coin toss",
    verdict: {
      early: (n) => `${n} more ${n === 1 ? "trade" : "trades"}, then we tell you whether luck can explain your result.`,
      better: "You are clearly better than a coin toss. Luck hardly explains it, but go on to be sure.",
      worse: "You are clearly worse than a coin toss. Your stops may be too tight or your targets too far.",
      luck: "Luck can still explain the difference between you and a coin toss. It takes more trades.",
    },
    reset: "Reset the score",
    resetAsk: "Delete all your trades? This cannot be undone.",
    foot: "The candles are past data from Binance. Every trade risks 1% of the virtual balance, and 0.1% in fees is taken off the result. When the stop and the target lie in the same candle, 1-minute candles decide. Your results stay in your own browser. This is practice, not investment advice; what worked in the past may not work in the future.",
  },

  forecast: {
    title: "Chart of the day",
    title2: "Can you beat a coin toss?",
    text: "One question a day, the same for everyone: will BTC rise or fall over the next day? Nobody knows the answer yet. Compare your hits with the crowd, with our bot BTC AI and with a coin toss.",
    note: "BTC/USDT, 4-hour candles. Times are in your local time.",
    window: (from, to) => `${from} – ${to}`,
    closesIn: (h, m) => `Voting closes in ${h ? h + " h " : ""}${m} min`,
    question: "Will BTC rise or fall in these 24 hours?",
    ways: { u: "Up", d: "Down" },
    hidden: "Vote to see what the crowd and the AI say. A vote cannot be changed.",
    voted: (when) => `Your vote is in. The result comes on ${when}.`,
    crowd: "Crowd",
    ai: "BTC AI",
    you: "You",
    coin: "Coin toss",
    voters: (n) => (n === 1 ? "1 vote" : `${n} votes`),
    aiSays: {
      long: "Betting on a rise right now (long).",
      short: "Betting on a fall right now (short).",
      none: "Waiting right now, no side taken.",
      unknown: "No news from it right now.",
    },
    share: "Share",
    copied: "Copied",
    shareText: (way) => `Chart of the day: I said "${way}" for BTC's next day. What do you say?`,
    yesterday: "The 24 hours of yesterday's question are running, so far:",
    youSaid: "You said:",
    holds: "right so far",
    fails: "wrong so far",
    missed: "You did not vote yesterday",
    scoreEyebrow: "score",
    score: "Who got it right?",
    expected: "expected",
    of: (right, all) => `${right} right of ${all}`,
    noAnswer: "no answer",
    right: "right",
    wrong: "wrong",
    few: (n) => (n ? `You have ${n} settled ${n === 1 ? "answer" : "answers"}. From 5 on we also show how much of it could be luck.` : "No settled answer yet. Your first result comes a day after voting closes."),
    luck: (n) => `If 1,000 people tossed a coin instead, ${n < 1 ? "fewer than 1" : `about ${n}`} would do at least as well as you.`,
    streak: (n) => `You were right ${n} times in a row.`,
    pastEyebrow: "latest questions",
    past: "What happened?",
    day: "Day it began",
    move: "BTC",
    foot: (n) => `The crowd counts on days with at least ${n} votes. Results are read from Binance's daily candle (start and end of the UTC day). This is a game without money or prizes, not investment advice.`,
    noChart: "The chart cannot be loaded right now, it will be tried again shortly.",
    errors: {
      over: "This question is closed. Reload the page for the new one.",
      many: "Too many requests came from this internet connection. Try again a little later.",
      offline: "Your vote could not be saved right now. Try again in a moment.",
    },
  },

  privacy: {
    eyebrow: "privacy",
    title: "Privacy notice",
    law: "Under Turkey's Personal Data Protection Law no. 6698 (KVKK). This translation is for information; the Turkish text is the binding one.",
    contact: "For other requests:",
    sections: (s) => [
      {
        h: "What do we collect?",
        p: (
          <>
            If you subscribe to the Telegram bot or choose a language there, we store your <b>Telegram chat id</b> (a number), the bots you picked, the kind of alert and the language.
            {s.email && " If you sign up by e-mail we also store your e-mail address."} We do not take your name, phone number, location or payment details. The site
            has no ads and no tracking cookies; the language you pick on the site and your practice results are kept in your own browser only. The page comes from Vercel's servers; when it opens, your
            browser connects to Google for the fonts and to Binance for prices. As on every site, these three see your internet address.
          </>
        ),
      },
      {
        h: "What is it for?",
        p: "Only to send you alerts when the bots you picked enter or leave a trade, and to let you manage your subscription. We do not share it, sell it or use it for advertising.",
      },
      ...(s.daily
        ? [
            {
              h: "The chart of the day game",
              p: "When you vote, your browser makes up a random number and keeps your votes. The number reaches us together with your vote; we do not store the number itself, only a digest of it that cannot be turned back, and we do not know who you are. A digest of your internet address is kept for about a day, so that a single connection cannot change the totals. Your record is deleted 180 days after your last vote and only the totals remain. The records lie on the servers of Upstash. If you clear this site's data in your browser, the number is gone as well.",
            },
          ]
        : []),
      {
        h: "Legal basis",
        p: (
          <>
            Your explicit consent (KVKK art. 5/1). You give it by writing {code("/subscribe")} to the bot{s.email && " or by clicking the link in the confirmation e-mail"}{" "}
            and withdraw it any time with {code("/unsubscribe")}.
          </>
        ),
      },
      {
        h: "How long do we keep it?",
        p: (
          <>
            As long as you are subscribed. Your record is deleted at once when you write {code("/unsubscribe")}, and when an alert finds the bot blocked or
            removed from the group. If you only chose a language, that stays until you write {code("/unsubscribe")}. Records of sent alerts are deleted after
            30 days. A backup is made every day; a deleted record stays in the backups for about 14 more days, then these are deleted too. The recycle bin of the cloud folder may keep a deleted backup for about another month.
          </>
        ),
      },
      {
        h: "Where is the data?",
        p: `On the machine that runs the bots (now a server in Germany); it is not put on this site. A copy of the daily backup lies on the site owner's computer and in their cloud folder. Alerts travel through Telegram${s.email ? ", e-mails through an e-mail delivery service" : ""}; your consent covers this transfer abroad.`,
      },
      {
        h: "Your rights",
        p: (
          <>
            Under KVKK art. 11 you may see, correct and delete your data. Write {code("/subscriptions")} to the bot to see what is stored and {code("/unsubscribe")} to
            delete it.
          </>
        ),
      },
      {
        h: "Important",
        p: "This site is for education. The bots trade a virtual balance (paper trading) and send no real orders. Neither the alerts nor anything on this site is investment advice.",
      },
    ],
  },
}

export const t = lang === "tr" ? tr : en
