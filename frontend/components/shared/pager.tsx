export function Pager({ page, pages, total, onChange }: { page: number; pages: number; total: number; onChange: (page: number) => void }) {
  return <nav aria-label="Pagination" className="flex items-center justify-between gap-4 py-4">
    <span>{total} results · Page {page} of {Math.max(1, pages)}</span>
    <div className="flex gap-4"><button disabled={page <= 1} onClick={() => onChange(page - 1)}>Previous</button>
    <button disabled={page >= pages} onClick={() => onChange(page + 1)}>Next</button></div>
  </nav>;
}
