import { cn } from "@/lib/cn";

/**
 * Simple table used by every list screen.
 * @param {{ columns: {key: string, header: string, className?: string, render: (row: object) => React.ReactNode}[],
 *           rows: object[], rowKey: (row: object) => string, emptyText: string, rowClassName?: (row: object) => string }} props
 */
export function DataTable({ columns, rows, rowKey, emptyText, rowClassName }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b text-left text-xs font-bold uppercase tracking-wider text-muted-foreground">
            {columns.map((column) => (
              <th key={column.key} scope="col" className={cn("px-5 py-3", column.className)}>
                {column.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 && (
            <tr>
              <td colSpan={columns.length} className="px-5 py-10 text-center text-muted-foreground">
                {emptyText}
              </td>
            </tr>
          )}
          {rows.map((row) => (
            <tr key={rowKey(row)} className={cn("border-b last:border-0 align-top", rowClassName?.(row))}>
              {columns.map((column) => (
                <td key={column.key} className={cn("px-5 py-4", column.className)}>
                  {column.render(row)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
