import type { Signal } from "./api";

type Advice = { title: string; short: string; causes: string; checks: string[] };

/** Sapan sinyale göre bakılacak yerler. Kesin teşhis değildir; kararı makineyi kontrol eden kişi verir. */
export const ADVICE: Record<Signal, Advice> = {
  rms: {
    title: "Genel titreşim arttı",
    short: "Titreşimi",
    causes: "Dengesizlik, mil ayarsızlığı, gevşek bağlantı veya ilerleyen aşınma olabilir.",
    checks: ["Gövde ve ayak cıvataları sıkı mı?", "Kaplin ve mil aynı hizada mı?", "Fan veya rotorda kir birikmiş mi?"],
  },
  kurtosis: {
    title: "Titreşimde darbeler başladı",
    short: "Darbe belirtisi",
    causes: "Rulman veya dişli yüzeyinde hasar başlangıcı ya da yetersiz yağlama olabilir.",
    checks: ["Rulmandan vuruntu veya sürtme sesi geliyor mu?", "Yağ yeterli mi, içinde metal parçacık var mı?", "Dişli yüzeylerinde çukur veya kırık var mı?"],
  },
  temperature: {
    title: "Makine normalinden sıcak",
    short: "Sıcaklığı",
    causes: "Yetersiz yağlama, tıkalı soğutma veya aşırı yük olabilir.",
    checks: ["Fan dönüyor mu, hava kanalları açık mı?", "Yağ seviyesi ve cinsi doğru mu?", "Ortam sıcaklığı veya yük arttı mı?"],
  },
  efficiency: {
    title: "Çalışıyor ama karşılığını vermiyor",
    short: "Çalışma verimi",
    causes: "Hava veya sıvı kaçağı, yıpranmış valf ya da kayan kayış olabilir.",
    checks: ["Hortum ve bağlantılarda kaçak var mı?", "Valfler tam kapanıyor mu?", "Kayış kayıyor mu, filtre tıkalı mı?"],
  },
  pressure: {
    title: "Basınç düştü",
    short: "Basıncı",
    causes: "Hava veya sıvı kaçağı, tıkalı filtre ya da yıpranmış valf olabilir.",
    checks: ["Hortum ve bağlantılarda kaçak var mı?", "Filtre tıkalı mı?", "Valfler tam kapanıyor mu?"],
  },
  motor_current: {
    title: "Motor akımı değişti",
    short: "Motor akımı",
    causes: "Akım arttıysa makine zorlanıyor, azaldıysa yükünü kaybetmiş olabilir.",
    checks: ["Artış varsa sıkışma, tıkanma veya kompresörde hava kaçağı var mı?", "Azalma varsa kayış kopmuş veya pompa boşa dönüyor mu?", "Besleme gerilimi ve bağlantılar normal mi?"],
  },
};
