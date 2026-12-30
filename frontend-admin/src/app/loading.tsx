import { DashboardSkeleton } from "@/components/skeletons";

export default function Loading() {
  return (
    <div className="p-6 max-w-[1600px] mx-auto">
      <DashboardSkeleton />
    </div>
  );
}
