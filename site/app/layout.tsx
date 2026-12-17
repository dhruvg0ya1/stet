import type { Metadata, Viewport } from "next";
import { Anek_Latin, Kalam, Red_Hat_Mono, STIX_Two_Text } from "next/font/google";
import Link from "next/link";
import { Track } from "@/components/Track";
import { REPO } from "@/lib/data";
import "katex/dist/katex.min.css";
import "./globals.css";

const anek = Anek_Latin({ subsets: ["latin", "latin-ext"], axes: ["wdth"], variable: "--anek", display: "swap" });
const stix = STIX_Two_Text({ subsets: ["latin", "latin-ext"], style: ["normal", "italic"], variable: "--stix", display: "swap" });
const kalam = Kalam({ subsets: ["latin"], weight: ["400", "700"], variable: "--kalam", display: "swap" });
const mono = Red_Hat_Mono({ subsets: ["latin"], variable: "--mono", display: "swap", preload: false });

const about = "AI writes the question in blue. Eight checks mark it in red. Nothing goes out until a separate proof agrees with the key.";
export const metadata: Metadata = {
  metadataBase: new URL("https://dhruvg0ya1.github.io"),
  title: { default: "Stet: CAT questions, marked before you see them", template: "%s | Stet" },
  description: about,
  authors: [{ name: "Dhruv Goyal", url: "https://github.com/dhruvg0ya1" }],
  openGraph: { title: "Stet: CAT questions, marked before you see them", description: about, type: "website", images: [`${process.env.NEXT_PUBLIC_BASE}/share.png`] },
  twitter: { card: "summary_large_image" },
};
export const viewport: Viewport = { themeColor: "#f8dde4" };

const NAV = [
  ["/bank", "The bank"],
  ["/mock", "Sit a paper"],
  ["/bench", "Try it live"],
  ["/results", "Results"],
  ["/desk", "Sign-off desk"],
  ["/how", "How it works"],
];

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en-IN" className={`${anek.variable} ${stix.variable} ${kalam.variable} ${mono.variable}`}>
      <body>
        <a className="skip" href="#main">Skip to the page</a>
        <Track />
        <header className="wrap flex flex-wrap items-baseline justify-between gap-x-10 gap-y-3 pt-6">
          <Link href="/" className="no-underline hover:no-underline" aria-label="Stet, home">
            <Logo />
          </Link>
          <nav aria-label="Main" className="-mx-2 flex flex-wrap gap-x-1 font-medium">
            {NAV.map(([href, name]) => (
              <Link key={href} href={href} className="px-2 py-2 decoration-transparent">{name}</Link>
            ))}
          </nav>
        </header>
        <main id="main">{children}</main>
        <footer className="wrap mt-28 pb-12">
          <div className="grid gap-x-16 gap-y-8 border-t-[1.5px] border-rule pt-7 md:grid-cols-[1.4fr_1fr_1fr]">
            <p className="max-w-[34em]">
              Built by <a href="https://github.com/dhruvg0ya1">Dhruv Goyal</a> in December 2026 as the screening assignment for AI Engineer, Retrieval and Evaluation, at AthenaPrep. It is not an AthenaPrep product.
            </p>
            <ul className="grid content-start gap-1">
              <li><a href={REPO}>Code and question bank on GitHub</a></li>
              <li><a href={`${process.env.NEXT_PUBLIC_BASE ?? ""}/demo.mp4`}>A short demo (video)</a></li>
              <li><a href={`${REPO}/blob/main/docs/Stet.pdf`}>The write-up (PDF)</a></li>
              <li><a href={`${REPO}/blob/main/docs/Stet-questions.pdf`}>Every question on paper (PDF)</a></li>
              <li><a href="https://linkedin.com/in/dhruvg0yal">Dhruv on LinkedIn</a></li>
            </ul>
            <p className="text-soft">Code is MIT. Reading passages are by their named authors, from The Public Domain Review, CC BY-SA 4.0. CAT is run by the IIMs, who have nothing to do with this.</p>
          </div>
        </footer>
      </body>
    </html>
  );
}

function Logo() {
  return (
    <span className="relative block pb-[11px] text-[2.35rem] font-bold leading-none tracking-[-0.03em]" style={{ fontStretch: "88%" }}>
      stet
      <span aria-hidden="true" className="absolute bottom-0 left-[2px] right-[1px] flex justify-between">
        {Array.from({ length: 6 }, (_, i) => <i key={i} className="block size-[5.5px] rounded-full bg-red" />)}
      </span>
    </span>
  );
}
