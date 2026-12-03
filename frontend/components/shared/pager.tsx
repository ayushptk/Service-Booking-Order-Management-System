import { ChevronLeft, ChevronRight } from "lucide-react";
export function Pager({ page, pages, total, onChange }: { page: number; pages: number; total: number; onChange: (page: number) => void }) {
  return <nav aria-label="Pagination" className="flex flex-wrap items-center justify-between gap-4 py-4 text-sm text-[#77736a]">
    <span>{total} results · Page {page} of {Math.max(1, pages)}</span>
    <div className="flex gap-2"><button className="flex items-center gap-1 rounded-xl border border-[#e7e1d5] bg-white px-3 py-2 font-medium text-[#39362f] transition hover:bg-[#fff6dc] disabled:cursor-not-allowed disabled:opacity-40" disabled={page <= 1} onClick={() => onChange(page - 1)}><ChevronLeft size={16}/> Previous</button>
    <button className="flex items-center gap-1 rounded-xl border border-[#e7e1d5] bg-white px-3 py-2 font-medium text-[#39362f] transition hover:bg-[#fff6dc] disabled:cursor-not-allowed disabled:opacity-40" disabled={page >= pages} onClick={() => onChange(page + 1)}>Next <ChevronRight size={16}/></button></div>
  </nav>;
}
