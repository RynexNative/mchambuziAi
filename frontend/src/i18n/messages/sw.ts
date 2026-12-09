import { brandFullName } from "../../lib/brand";
import { appSw } from "./app-sw";
import type { Messages } from "./en";

/** Kiswahili UI text. Draft wording: have a fluent speaker review it before release. */
export const sw: Messages = {
  app: appSw,
  common: {
    skipToContent: "Ruka hadi maudhui makuu",
    disclaimer: "Ripoti hii ni msaada tu; uamuzi wa mwisho ni wa mkaguzi binadamu.",
    languageSwitch: "Lugha",
    logIn: "Ingia",
  },
  nav: {
    label: "Kuu",
    howItWorks: "Jinsi inavyofanya kazi",
    sources: "Vyanzo",
    privacy: "Faragha",
    institutions: "Kwa taasisi",
  },
  hero: {
    eyebrow: "Ukaguzi wa mfanano kwa tafiti za Tanzania",
    title: { before: "Kila kifungu, hadi", accent: "chanzo", after: "chake." },
    lead: `${brandFullName} inalinganisha tasnifu na makala na tasnifu za zamani za taasisi yako pamoja na vyanzo vya kitaaluma vilivyo wazi, kwa Kiingereza na Kiswahili, na hata kati ya lugha hizo mbili.`,
    primaryCta: "Kagua tasnifu",
    secondaryCta: "Ona jinsi inavyofanya kazi",
    imageAlt: "Roboti ikisoma kitabu ndani ya ukumbi tulivu wenye mwanga",
  },
  matchPreview: {
    label: "Mfano wa mfanano wa tafsiri",
    type: "Tafsiri",
    languages: "Kiswahili ↔ Kiingereza",
    similarityLabel: "Mfanano wa maana",
    note: "Kimewekwa alama kwa ukaguzi. Binadamu ndiye anaamua.",
  },
  features: {
    exact: {
      title: "Nakala halisi",
      text: "Mfululizo wa maneno yaliyonakiliwa, ukilinganishwa na kila chanzo.",
    },
    paraphrase: {
      title: "Maana zinazofanana",
      text: "Vifungu vilivyoandikwa upya lakini vinasema jambo lile lile.",
    },
    translation: {
      title: "Kiingereza ↔ Kiswahili",
      text: "Vifungu vilivyotafsiriwa vinaoanishwa kati ya lugha hizo mbili.",
    },
    review: {
      title: "AI inakagua, binadamu anaamua",
      text: "Kila alama inaelezwa, kisha uamuzi unaachwa kwa mkaguzi.",
    },
  },
  translation: {
    eyebrow: "Imejengwa kwa lugha mbili",
    title: { before: "Tafsiri bado ni", accent: "mfanano.", after: "" },
    body: `Makala ya Kiingereza iliyoandikwa upya kwa Kiswahili huonekana mpya kwa zana zinazolinganisha maneno tu. ${brandFullName} inalinganisha maana, kwa hiyo jozi hiyo hupatikana na kuonyeshwa ubavu kwa ubavu, kila lugha ikiwa na lebo yake.`,
    imageAlt:
      "Kurasa mbili zilizochapishwa zikiunganishwa na nyuzi zinazong'aa kati ya mistari inayofanana",
    stats: {
      languages: { value: "EN + SW", label: "Lugha zote mbili zinafanya kazi sawasawa" },
      types: { value: "Aina 3", label: "Nakala halisi, maana, tafsiri" },
    },
  },
  repository: {
    eyebrow: "Kumbukumbu ya taasisi yako",
    title: "Tasnifu ambazo hazikuwahi kuwa mtandaoni, sasa ni sehemu ya kila ukaguzi.",
    body: "Tasnifu za zamani za ndani zinaongezwa kwenye maktaba yako ya tasnifu. Ni admin pekee anayeweza kuongeza hati, kwa hatua ya makusudi. Hati iliyopakiwa na mhadhiri haiongezwi yenyewe.",
  },
  howItWorks: {
    title: { before: "Kutoka kupakia hadi", accent: "uamuzi", after: "wako." },
    note: "Dakika chache kwa kila hati. Unaweza kuondoka kwenye ukurasa wakati inaendelea.",
    steps: {
      upload: {
        title: "Pakia",
        text: "Tasnifu, tasnifu ya uzamili au makala kwa PDF au DOCX. Kurasa zilizoskaniwa zinasomwa kwa OCR.",
      },
      analyse: {
        title: "Chambua",
        text: "Inalinganishwa na maktaba yako ya tasnifu na OpenAlex, Crossref na CORE.",
      },
      review: {
        title: "Kagua",
        text: "Soma vifungu vilivyoangaziwa ubavu kwa ubavu, vyanzo vikiwa na namba.",
      },
      decide: {
        title: "Amua",
        text: "Ondoa vilivyonukuliwa ipasavyo, pakua PDF, kisha fanya uamuzi wako.",
      },
    },
  },
  principles: {
    eyebrow: "Misingi yetu",
    title: { before: "Inasaidia. Haihukumu", accent: "kamwe.", after: "" },
    imageAlt: "Mhadhiri akisoma tasnifu iliyochapishwa mezani kwake",
    items: {
      verdict: {
        title: "Asilimia si hukumu",
        text: "Ripoti inaonyesha kilicholinganishwa na kilichowekwa kando, si kufaulu wala kufeli.",
      },
      citation: {
        title: "Unukuu sahihi hauhesabiwi",
        text: "Vifungu vilivyonukuliwa na kutajwa, marejeo na ukurasa wa jina vinaondolewa.",
      },
      coverage: {
        title: "Uwazi kuhusu wigo",
        text: "Kila ripoti inaorodhesha vyanzo vilivyotafutwa na vile vilivyorukwa.",
      },
      privacy: {
        title: "Faragha tangu mwanzo",
        text: "Ni kifungu chenye alama pekee kinachotumwa kwa AI, ambayo inaweza kuendeshwa kwenye seva yako.",
      },
    },
  },
  coverage: {
    compared: {
      title: "Kinacholinganishwa",
      text: "Maktaba ya tasnifu za zamani za taasisi yako · OpenAlex · Crossref · CORE (muhtasari na maandishi kamili ya wazi)",
    },
    notYet: {
      title: "Kisicholinganishwa, bado",
      text: "Maandishi kamili ya majarida ya kulipia · sehemu kubwa ya mtandao · maktaba za tasnifu za taasisi nyingine, zinazohitaji makubaliano ya kushirikiana data",
    },
  },
  demo: {
    title: `Leta ${brandFullName} kwenye taasisi yako.`,
    body: "Akaunti zinaundwa na admin wa taasisi yako. Tuambie tukufikie wapi na tutaandaa onyesho.",
    emailLabel: "Barua pepe yako ya kazini",
    emailPlaceholder: "jina@chuo.ac.tz",
    submit: "Omba onyesho",
    invalidEmail: "Andika barua pepe sahihi, kwa mfano jina@chuo.ac.tz.",
    mailSubject: `Ombi la onyesho la ${brandFullName}`,
    mailBody: "Tafadhali wasiliana nami kuhusu onyesho. Barua pepe yangu: {email}",
  },
  footer: {
    links: { coverage: "Kuhusu wigo", privacy: "Faragha", contact: "Mawasiliano" },
  },
};
