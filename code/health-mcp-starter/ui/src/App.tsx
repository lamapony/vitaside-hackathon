import { useEffect, useMemo, useState } from "react";

import type { UserContext } from "./api";
import { DashboardSkeleton } from "./components/DashboardSkeleton";
import { ErrorBox, Loading, PartialErrorBanner } from "./components/Loading";
import { Sidebar, type TabId } from "./components/Sidebar";
import {
  isDemoMode,
  isForceDemo,
  setForceDemo,
  subscribeDemoMode
} from "./demoTransport";
import { useAppData } from "./hooks/useAppData";
import { Capture } from "./pages/Capture";
import { Condition } from "./pages/Condition";
import { Dashboard } from "./pages/Dashboard";
import { DataSources } from "./pages/DataSources";
import { DoctorHandoff } from "./pages/DoctorHandoff";
import { MyContext } from "./pages/MyContext";
import { PromoPage } from "./pages/PromoPage";
import { SidecarPage } from "./pages/Sidecar";
import { Smart } from "./pages/Smart";
import { Timeline as TimelinePage } from "./pages/Timeline";


export function DemoStatusStrip({ active, forced }: { active: boolean; forced: boolean }) {
  const chooseMode = (forceDemo: boolean) => {
    setForceDemo(forceDemo);
    window.location.reload();
  };

  if (!active && !forced) {
    return (
      <div className="demo-strip live" role="status">
        <span className="demo-dot" />
        <span className="demo-label">Live API connected</span>
        <button type="button" className="demo-btn" onClick={() => chooseMode(true)}>
          Use sample data
        </button>
      </div>
    );
  }

  return (
    <div className="demo-strip sample" role="status">
      <span className="demo-dot" />
      <span className="demo-label">
        {forced ? "Sample data · demo presentation" : "Sample data — live API not reachable"}
      </span>
      <button type="button" className="demo-btn" onClick={() => chooseMode(false)}>
        Try live API
      </button>
    </div>
  );
}


export default function App() {
  const [tab, setTab] = useState<TabId>("dashboard");
  const [activeSignal, setActiveSignal] = useState("all");
  const [demoActive, setDemoActive] = useState(isDemoMode());
  const [showPromo, setShowPromo] = useState(() => {
    const params = new URLSearchParams(window.location.search);
    return isForceDemo() && params.get("view") !== "brief";
  });
  const [online, setOnline] = useState(() => typeof navigator === "undefined" || navigator.onLine);
  const data = useAppData(tab);

  useEffect(() => subscribeDemoMode(() => setDemoActive(isDemoMode())), []);
  useEffect(() => {
    const syncPublicView = () => {
      const params = new URLSearchParams(window.location.search);
      setShowPromo(isForceDemo() && params.get("view") !== "brief");
    };
    window.addEventListener("popstate", syncPublicView);
    return () => window.removeEventListener("popstate", syncPublicView);
  }, []);
  useEffect(() => {
    const markOnline = () => setOnline(true);
    const markOffline = () => setOnline(false);
    window.addEventListener("online", markOnline);
    window.addEventListener("offline", markOffline);
    return () => {
      window.removeEventListener("online", markOnline);
      window.removeEventListener("offline", markOffline);
    };
  }, []);

  const disclaimer = useMemo(
    () => data.briefing?.disclaimer
      ?? data.timeline?.disclaimer
      ?? "Patterns for self-awareness — not medical diagnosis.",
    [data.briefing, data.timeline]
  );

  async function handleContextChange(context: UserContext) {
    data.setUserContext(context);
    await Promise.all([data.refreshNextSteps(), data.refreshActionLoop()]);
  }

  function openSampleBrief() {
    const next = new URL(window.location.href);
    next.searchParams.set("view", "brief");
    window.history.pushState({}, "", next);
    setShowPromo(false);
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  const pageErrorVisible = tab === "condition" || tab === "datasources" || tab === "smart";
  const ready = !data.loading && !data.fatalError;

  if (showPromo) {
    return <PromoPage onEnter={openSampleBrief} />;
  }

  return (
    <div className="app-layout">
      <Sidebar
        active={tab}
        onChange={setTab}
        pendingSuggestions={data.nextStepsData?.pending_suggestions ?? 0}
        displayName={data.userContext?.profile?.display_name}
      />

      <div className="main-column">
        <DemoStatusStrip active={demoActive} forced={isForceDemo()} />
        {!online && (
          <div className="offline-strip" role="status">
            You’re offline. Already loaded local data stays visible; no health data is being sent.
          </div>
        )}
        <main>
          {data.loading && tab === "dashboard" && <DashboardSkeleton />}
          {data.loading && tab !== "dashboard" && <Loading label="Loading your data…" />}
          {data.fatalError && <ErrorBox message={data.fatalError} onRetry={data.retryInitial} />}
          {data.error && pageErrorVisible && (
            <div className="notice-box" role="status">
              <strong>Part of this page didn't load</strong>
              <p>{data.error}</p>
            </div>
          )}
          {ready && data.partialErrors.length > 0 && (
            <PartialErrorBanner endpoints={data.partialErrors} />
          )}
          {ready && tab === "dashboard" && (
            <Dashboard
              briefing={data.briefing}
              sidecar={data.sidecar}
              demoMode={demoActive}
              context={data.userContext}
              nextSteps={data.nextStepsData?.steps ?? []}
              actionLoop={data.actionLoop}
              actionLoopBusy={data.actionLoopBusy}
              actionLoopError={data.actionLoopError}
              onStartAction={data.startActionLoop}
              onCheckInAction={data.checkInActionLoop}
              onCloseAction={data.closeActionLoop}
              pilot={data.pilot}
              pilotBusy={data.pilotBusy}
              pilotError={data.pilotError}
              onEnrollPilot={data.enrollPilot}
              onWithdrawPilot={data.withdrawPilot}
              timelineEntries={data.timeline?.entries ?? []}
              pendingSuggestions={data.nextStepsData?.pending_suggestions ?? 0}
              onNavigate={setTab}
            />
          )}
          {ready && tab === "context" && (
            <MyContext
              context={data.userContext}
              onContextChange={handleContextChange}
              onSuggestionsApplied={data.refreshNextSteps}
            />
          )}
          {ready && tab === "timeline" && (
            <TimelinePage
              entries={data.timeline?.entries ?? []}
              activeSignal={activeSignal}
              setActiveSignal={setActiveSignal}
            />
          )}
          {ready && tab === "condition" && (
            <Condition
              packs={data.packs}
              selected={data.selectedPack}
              setSelected={data.setSelectedPack}
              report={data.condition}
            />
          )}
          {ready && tab === "doctor" && (
            <DoctorHandoff questions={data.questions} context={data.userContext} />
          )}
          {ready && tab === "datasources" && (
            data.wave2Loading && !data.dataSources
              ? <Loading />
              : <DataSources data={data.dataSources} />
          )}
          {ready && tab === "smart" && (
            data.wave2Loading && !data.smart
              ? <Loading />
              : <Smart smart={data.smart} narrative={data.narrative} />
          )}
          {ready && tab === "sidecar" && <SidecarPage sidecar={data.sidecar} />}
          {ready && tab === "capture" && <Capture onContextChange={handleContextChange} />}
        </main>

        <footer>
          <span>{disclaimer}</span>
          <span>Processed locally · sidecar access is logged for your review</span>
        </footer>
      </div>
    </div>
  );
}
