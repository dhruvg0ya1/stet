import Link from "next/link";

export default function NotFound() {
  return (
    <section className="wrap pt-12">
      <h1>Not in this paper</h1>
      <p className="lead mb-7 mt-5">There is no page here. The question may have been struck, or the link has a slip in it.</p>
      <Link className="btn" href="/bank">Open the bank</Link>
    </section>
  );
}
