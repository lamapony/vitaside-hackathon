export function DashboardSkeleton() {
  return (
    <div className="dashboard-skeleton" role="status" aria-label="Building today’s private brief">
      <div aria-hidden="true" className="dashboard-skeleton-shapes">
        <div className="skel skel-welcome" />
        <div className="skel skel-focus" />
        <div className="skel-grid">
          <div className="skel skel-card tall" />
          <div className="skel skel-card" />
        </div>
      </div>
    </div>
  );
}
