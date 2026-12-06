import { Card } from "@/components/ui/Card";

/** Summary number card shown above list screens (W-34, W-36). */
export function StatCard({ label, value }) {
  return (
    <Card className="p-6">
      <p className="text-sm text-muted-foreground">{label}</p>
      <p className="mt-2 text-4xl font-extrabold">{value}</p>
    </Card>
  );
}
