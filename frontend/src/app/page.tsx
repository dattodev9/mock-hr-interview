import Link from "next/link";

export default function HomePage() {
  return (
    <div className="max-w-3xl mx-auto px-4 py-16 text-center">
      <h1 className="text-4xl font-extrabold text-slate-900 tracking-tight">Mock HR Interview</h1>
      <p className="mt-4 text-lg text-slate-600">
        AI-assisted interview scoring. The system suggests, HR decides.
      </p>
      <div className="mt-10 flex flex-col sm:flex-row justify-center gap-3">
        <Link href="/interview/demo" className="px-5 py-2.5 rounded-xl bg-teal-600 text-white font-medium hover:bg-teal-700">
          Try the candidate demo
        </Link>
        <Link href="/hr" className="px-5 py-2.5 rounded-xl bg-indigo-600 text-white font-medium hover:bg-indigo-700">
          HR sign-in
        </Link>
      </div>
    </div>
  );
}
