import { brandFullName } from "../../lib/brand";
import { appEn } from "./app-en";

/**
 * English UI text. This object defines the shape every other language must follow
 * (see `Messages`). Headings with an accent word are split into `before`/`accent`/`after`.
 */
export const en = {
  app: appEn,
  common: {
    skipToContent: "Skip to main content",
    disclaimer: "This report assists; final judgement belongs to a human reviewer.",
    languageSwitch: "Language",
    logIn: "Log in",
  },
  nav: {
    label: "Main",
    howItWorks: "How it works",
    sources: "Sources",
    privacy: "Privacy",
    institutions: "For institutions",
  },
  hero: {
    eyebrow: "Similarity review for Tanzanian research",
    title: { before: "Every passage, traced to its", accent: "source.", after: "" },
    lead: `${brandFullName} compares theses and papers with your institution's past theses and open academic sources, in English and Kiswahili, and even across the two.`,
    primaryCta: "Check a thesis",
    secondaryCta: "See how it works",
    imageAlt: "A robot reading a book in a quiet, light-filled hall",
  },
  matchPreview: {
    label: "Example of a translation match",
    type: "Translation",
    languages: "Kiswahili ↔ English",
    similarityLabel: "Meaning similarity",
    note: "Flagged for review. A human decides.",
  },
  features: {
    exact: { title: "Exact copies", text: "Copied runs of words, matched against every source." },
    paraphrase: {
      title: "Paraphrase by meaning",
      text: "Reworded passages that say the same thing.",
    },
    translation: {
      title: "English ↔ Kiswahili",
      text: "Translated passages paired across the two languages.",
    },
    review: {
      title: "AI review, human decision",
      text: "Each flag explained, then left to the reviewer.",
    },
  },
  translation: {
    eyebrow: "Built for two languages",
    title: { before: "A translation is still a", accent: "match.", after: "" },
    body: `An English article rewritten in Kiswahili looks original to tools that only compare words. ${brandFullName} compares meaning, so the pair is found and shown side by side, with each language labelled.`,
    imageAlt: "Two printed pages joined by glowing threads between matching lines",
    stats: {
      languages: { value: "EN + SW", label: "Both languages work equally well" },
      types: { value: "3 types", label: "Exact, paraphrase, translation" },
    },
  },
  repository: {
    eyebrow: "Your institution's memory",
    title: "The theses that were never online, now part of every check.",
    body: "Past local theses join the comparison repository. Only an admin can add a document to it, with an explicit action. A lecturer's upload is never added on its own.",
  },
  howItWorks: {
    title: { before: "From upload to", accent: "your", after: "judgement." },
    note: "A few minutes per document. You can leave the page while it runs.",
    steps: {
      upload: {
        title: "Upload",
        text: "A PDF or DOCX thesis, dissertation or paper. Scanned pages are read by OCR.",
      },
      analyse: {
        title: "Analyse",
        text: "Compared with your repository and OpenAlex, Crossref and CORE.",
      },
      review: {
        title: "Review",
        text: "Read highlighted passages side by side, with sources numbered.",
      },
      decide: {
        title: "Decide",
        text: "Exclude what was cited correctly, export the PDF, make your call.",
      },
    },
  },
  principles: {
    eyebrow: "Our principles",
    title: { before: "It assists. It never", accent: "judges.", after: "" },
    imageAlt: "A lecturer reading a printed thesis at her desk",
    items: {
      verdict: {
        title: "A percentage is not a verdict",
        text: "The report shows what was compared and what was set aside, never pass or fail.",
      },
      citation: {
        title: "Correct citation is not counted",
        text: "Quoted and cited passages, references and the title page are excluded.",
      },
      coverage: {
        title: "Honest about coverage",
        text: "Every report lists the sources searched and any that were skipped.",
      },
      privacy: {
        title: "Private by design",
        text: "Only the flagged passage is sent to the AI, which can run on your own server.",
      },
    },
  },
  coverage: {
    compared: {
      title: "What is compared",
      text: "Your institution's repository of past theses · OpenAlex · Crossref · CORE (open-access abstracts and full text)",
    },
    notYet: {
      title: "What is not, yet",
      text: "Paywalled journal full text · most of the web · other institutions' repositories, which need data-sharing agreements",
    },
  },
  demo: {
    title: `Bring ${brandFullName} to your institution.`,
    body: "Accounts are created by your institution's admin. Tell us where to reach you and we will set up a demo.",
    emailLabel: "Your work email",
    emailPlaceholder: "name@university.ac.tz",
    submit: "Request a demo",
    invalidEmail: "Enter a valid email address, for example name@university.ac.tz.",
    mailSubject: `${brandFullName} demo request`,
    mailBody: "Please contact me about a demo. My email: {email}",
  },
  footer: {
    links: { coverage: "About coverage", privacy: "Privacy", contact: "Contact" },
  },
};

export type Messages = typeof en;
