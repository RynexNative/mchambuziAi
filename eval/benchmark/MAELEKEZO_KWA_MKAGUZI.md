# Maelekezo kwa mkaguzi wa Kiswahili

Asante kwa kukubali kukagua sentensi hizi.

## Kazi hii ni ya nini?

Tunajenga mfumo unaogundua mtu anapotafsiri maandishi ya mtu mwingine (kutoka Kiingereza kwenda
Kiswahili, au kinyume chake) na kuyawasilisha kama kazi yake. Kabla ya kuujenga, tunapima programu
mbili za kompyuta ili kujua ipi inatambua vizuri zaidi kwamba sentensi ya Kiingereza na ya Kiswahili
zina maana moja.

Kipimo hicho kinategemea jozi 600 za sentensi zilizo kwenye faili **`jozi_za_sentensi.csv`**. Kila mstari una
sentensi ya Kiingereza na tafsiri yake ya Kiswahili. Tafsiri hizo ni **rasimu zilizoandikwa na
kompyuta (AI)**, kwa hiyo zinaweza kuwa na makosa. Tunakuomba uzikague. Tafsiri isiposahihishwa,
kipimo chetu kitatoa majibu yasiyo sahihi.

## Jinsi ya kufungua faili

Fungua `jozi_za_sentensi.csv` kwa Excel, LibreOffice Calc au Google Sheets. Ukimaliza, lihifadhi
tena kama **CSV (UTF-8)** bila kubadilisha jina lake wala majina ya safu (columns).

| Safu | Maana | Je, unabadilisha? |
|---|---|---|
| `id` | Namba ya jozi (p001 hadi p600) | Hapana |
| `eneo` | Fani ya sentensi (elimu, afya, kilimo...) | Hapana |
| `kundi` | Namba ya kundi la sentensi zinazokaribiana (k001 hadi k100). Wazi kwa p001 hadi p100 | Hapana |
| `aina_ugumu` | Kipengele kinachotofautisha sentensi hii na ya `msingi` ya kundi lake | Hapana |
| `english` | Sentensi ya Kiingereza | Hapana (andika kwenye `maoni` ikiwa ina tatizo) |
| `kiswahili_rasimu` | Tafsiri iliyoandikwa na AI | Hapana |
| `kiswahili_iliyokaguliwa` | Tafsiri sahihi | **Ndiyo**, ukirekebisha tu |
| `hali` | Hali ya ukaguzi | **Ndiyo**, kila mstari |
| `maoni` | Maelezo yako | Si lazima |

## Hatua kwa kila mstari

1. Soma sentensi ya Kiingereza, kisha tafsiri ya rasimu.
2. Jaza safu ya `hali` kwa neno mojawapo kati ya haya:
   - **`sawa`**: tafsiri ni sahihi na inasomeka kama Kiswahili cha kitaaluma. Acha
     `kiswahili_iliyokaguliwa` wazi.
   - **`imerekebishwa`**: andika tafsiri sahihi kamili kwenye `kiswahili_iliyokaguliwa`.
   - **`ikataliwe`**: sentensi haifai kabisa (mfano, Kiingereza chenyewe kina kosa au hakieleweki).
     Eleza sababu kwenye `maoni`.

## Sehemu mbili za faili

- **p001 hadi p100 (`aina_ugumu = rahisi`)**: sentensi za kawaida, kila moja ya mada tofauti.
- **p101 hadi p600 (makundi 100 ya sentensi 5)**: hizi ndizo ngumu. Kila kundi lina sentensi ya
  `msingi` na sentensi nne zinazokaribiana nayo sana, lakini zinatofautiana kwa **jambo moja tu**:

| `aina_ugumu` | Kinachobadilika | Mfano (kutoka kwa "...iliongeza mahudhurio...") |
|---|---|---|
| `kukanusha` | Kukanusha | "...haikuongeza mahudhurio..." |
| `mwelekeo` | Mwelekeo / kinyume | "...ilipunguza mahudhurio..." |
| `namba` | Namba, mwaka, kipimo | "asilimia 35" → "asilimia 53" |
| `mtendaji` | Nani alifanya nini kwa nani | "Wazazi waliwalaumu walimu" → "Walimu waliwalaumu wazazi" |
| `walengwa` | Kundi au kitu kinachohusika | "wanafunzi wa msingi" → "wanafunzi wa sekondari" |
| `kiwango` | Wingi au uhakika | "wengi" → "wachache"; "ilifanya" → "huenda ilifanya" |
| `wakati` | Wakati | "kabla ya" → "baada ya" |
| `sababu` | Sababu | "kwa sababu ya ukubwa wa madarasa" → "...uhaba wa vitabu" |
| `mahali` | Mahali | "vijijini" → "mijini" |
| `kitendo` | Kitendo | "walimiliki" → "walilima" |

### Muhimu sana kwa makundi

1. **Tofauti lazima ibaki kwenye tafsiri.** Ikiwa Kiingereza kinasema "fewer", Kiswahili kisiseme
   "zaidi". Ikiwa ni "did not", lazima kuwe na ukanushaji. Tofauti hii ndiyo kipimo chenyewe.
2. **Tafsiri mbili zisifanane kabisa.** Sentensi tano za kundi moja lazima ziwe na tafsiri tano
   tofauti. Ukiona mbili zinafanana, rekebisha moja ili ilingane na Kiingereza chake.
3. **Tumia maneno yaleyale kwa sehemu zisizobadilika.** Ikiwa sentensi ya `msingi` inatumia
   "ushauri elekezi", zingine za kundi hilo zitumie neno hilohilo. Badilisha tu kile kinachotofautiana.
4. **Usisahihishe ukweli wa kihistoria au wa kitakwimu.** Baadhi ya sentensi si za kweli kwa
   makusudi (mfano mwaka tofauti wa Vita vya Maji Maji). Zinatumika kupima kompyuta tu. Tafsiri
   kile kilichoandikwa, hata kama si kweli.

## Tafsiri nzuri ni ipi?

- **Maana ileile.** Isiongeze wala kupunguza wazo lolote la sentensi ya Kiingereza.
- **Kiswahili sanifu cha kitaaluma**, kama kile kinachoandikwa kwenye tasnifu za chuo kikuu.
- **Istilahi sahihi.** Kwa mfano, ikiwa kuna istilahi inayotumika zaidi vyuoni kuliko iliyotumika
  (mfano "hojaji" dhidi ya "dodoso"), tumia ile inayotumika zaidi na uitaje kwenye `maoni`.
- **Isiwe neno kwa neno.** Ikiwa rasimu inasomeka kama tafsiri ya kompyuta, iandike upya kwa
  mtiririko wa asili wa Kiswahili.

Usijaribu kuzifanya sentensi zote ziwe rahisi kwa kompyuta. Lengo ni Kiswahili halisi kama
kinavyoandikwa na wasomi.

## Ukimaliza

Rudisha faili kwa timu ya maendeleo. Tafadhali tuambie pia jina lako na tarehe ya ukaguzi ili
tuyaandike kwenye ripoti ya matokeo (au tuambie ikiwa hutaki jina lako litajwe).

---

### Kwa timu ya maendeleo (taarifa za chanzo)

- **Hali ya ukaguzi:** mmiliki wa mradi alithibitisha tarehe 2026-12-06 kuwa jozi zote 600
  zimekaguliwa bila marekebisho (hali = `sawa`).
- Rasimu zote 600 ziliandikwa na **Claude Opus 5.5** (`claude-opus-5-5`) tarehe 2026-12-06, ndani
  ya kikao cha Claude Code. Hakuna API key iliyotumika, na hakuna maandishi ya mwanafunzi
  yaliyotumika.
- Sentensi ni za kubuni, za mtindo wa tasnifu za Tanzania, katika fani 10.
  - p001 hadi p100: jozi rahisi, 10 kwa kila fani.
  - p101 hadi p600: makundi 100 ya sentensi 5 (10 kwa kila fani) zinazotofautiana kwa kipengele
    kimoja. Hizi ni hard negatives: model lazima itofautishe "iliongeza" na "ilipunguza", au
    "wazazi waliwalaumu walimu" na "walimu waliwalaumu wazazi". Hilo ndilo tatizo halisi la
    kugundua tafsiri ndani ya maelfu ya vipande vya tasnifu za fani moja.
- Ripoti inaonyesha Recall@1 kwa kila `aina_ugumu`, pamoja na idadi ya makosa yaliyochanganya
  sentensi na nyingine ya kundi lake.
- Script ya benchmark itatumia `kiswahili_iliyokaguliwa` ikiwa imejazwa, vinginevyo
  `kiswahili_rasimu`, na itaruka jozi zenye `hali = ikataliwe`. Haitaanza kupima mpaka kila mstari
  uwe na `hali` tofauti na `inasubiri`.

---

## Kazi ya pili: sentensi zilizoandikwa upya (paraphrase)

Faili: **`paraphrases.csv`** (mistari 60).

Mwanafunzi anaweza kuchukua sentensi ya mtu mwingine na kuiandika upya kwa maneno yake, bila kubadilisha
maana. Tunataka mfumo ugundue hili. Ili kuupima, tunahitaji sentensi asili na toleo lake lililoandikwa
upya. Matoleo hayo yameandikwa na AI, kwa hiyo yanahitaji ukaguzi wako.

Kagua mistari yenye `lugha` = `sw` (30). Mistari ya Kiingereza ina `hali` = `sawa` tayari, lakini
ukiona tatizo andika kwenye `maoni`.

| Safu | Maana | Je, unabadilisha? |
|---|---|---|
| `id` | Namba ya mstari (r001 hadi r060) | Hapana |
| `chanzo_id` | Jozi ya `jozi_za_sentensi.csv` ambayo sentensi asili imetoka | Hapana |
| `lugha` | `en` au `sw` | Hapana |
| `asili` | Sentensi asili | Hapana |
| `paraphrase_rasimu` | Toleo lililoandikwa upya na AI | Hapana |
| `paraphrase_iliyokaguliwa` | Toleo sahihi | **Ndiyo**, ukirekebisha tu |
| `hali` | `inasubiri`, `sawa`, `imerekebishwa` au `ina_tatizo` | **Ndiyo** |
| `maoni` | Maelezo yako | Ukipenda |

Toleo zuri lililoandikwa upya:

1. **Lina maana ile ile** na sentensi asili. Halijaongeza wala kupunguza taarifa muhimu (namba,
   mahali, nani alifanya nini).
2. **Limebadilisha maneno na muundo** kwa kiasi kikubwa, kama mwanafunzi anayejaribu kuficha kwamba
   amenakili. Lisiwe nakala yenye neno moja tu lililobadilika.
3. **Ni Kiswahili sanifu na cha kawaida** katika maandishi ya kitaaluma.

Ikiwa toleo ni sahihi, weka `hali` = `sawa`. Ukilirekebisha, andika toleo sahihi kwenye
`paraphrase_iliyokaguliwa` na weka `hali` = `imerekebishwa`.
