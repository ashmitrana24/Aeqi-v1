import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { AeqiLogo, CornerDots } from "@/components/landing/Icons";

export const metadata = {
  title: "Not open yet | Aeqi",
  description: "The Aeqi workbench is not open yet.",
};

export default function OpeningSoonPage() {
  return (
    <div className="flex min-h-screen flex-col bg-stone-100 px-4 py-8 font-sans text-stone-900">
      <header className="mx-auto w-full max-w-md">
        <Link href="/" aria-label="Aeqi home" className="inline-flex">
          <AeqiLogo decorative logoClassName="h-9 w-auto" className="text-stone-900" />
        </Link>
      </header>

      <main className="mx-auto my-auto w-full max-w-md">
        <div className="relative border border-stone-300 bg-stone-50 p-8 sm:p-10">
          <CornerDots />
          <h1 className="text-[24px] sm:text-[26px] font-semibold leading-tight tracking-[-0.02em] text-stone-950">
            The workbench is not open yet
          </h1>
          <p className="mt-3 text-sm leading-relaxed text-stone-600">
            You can look around the website today. Accounts and contract uploads will open later.
          </p>
          <Link
            href="/"
            className="mt-8 flex h-12 items-center justify-center gap-2 rounded-md border-x border-t border-b-2 border-stone-950 bg-stone-900 px-5 font-mono text-[13px] uppercase tracking-[0.84px] text-stone-50 transition-all hover:bg-stone-800 active:translate-y-[1px] active:border-b"
          >
            <ArrowLeft className="size-3.5" aria-hidden="true" />
            Back to the website
          </Link>
        </div>
      </main>
    </div>
  );
}
