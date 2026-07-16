import { useCallback, useEffect, useState } from "react";

import {
  ActionLoopResponse,
  Briefing,
  ConditionPack,
  ConditionReport,
  DataSourcesResponse,
  Narrative,
  NextStepsResponse,
  PilotResponse,
  Questions,
  Sidecar,
  SmartAnalysis,
  Timeline,
  UserContext,
  UserContextResponse,
  getJson,
  postJson
} from "../api";
import type { TabId } from "../components/Sidebar";


type JsonFetcher = <T>(url: string) => Promise<T>;

export type InitialSnapshot = {
  briefing?: Briefing;
  timeline?: Timeline;
  sidecar?: Sidecar;
  packs: ConditionPack[];
  userContext?: UserContext;
  questions?: Questions;
  nextSteps?: NextStepsResponse;
  actionLoop?: ActionLoopResponse;
  pilot?: PilotResponse;
  failures: string[];
  coreLoaded: boolean;
};

export async function loadInitialSnapshot(fetcher: JsonFetcher = getJson): Promise<InitialSnapshot> {
  const results = await Promise.allSettled([
    fetcher<Briefing>("/api/briefing"),
    fetcher<Timeline>("/api/timeline"),
    fetcher<Sidecar>("/api/sidecar"),
    fetcher<{ packs: ConditionPack[] }>("/api/condition-packs"),
    fetcher<UserContextResponse>("/api/user-context"),
    fetcher<Questions>("/api/questions"),
    fetcher<NextStepsResponse>("/api/next-steps?condition_id=migraine"),
    fetcher<ActionLoopResponse>("/api/action-loop"),
    fetcher<PilotResponse>("/api/pilot")
  ] as const);
  const names = [
    "briefing",
    "timeline",
    "sidecar",
    "condition-packs",
    "user-context",
    "questions",
    "next-steps",
    "action-loop",
    "pilot"
  ];
  const failures = results.flatMap((result, index) =>
    result.status === "rejected" ? [names[index]] : []
  );
  const [briefing, timeline, sidecar, packs, context, questions, nextSteps, actionLoop, pilot] = results;

  return {
    briefing: briefing.status === "fulfilled" ? briefing.value : undefined,
    timeline: timeline.status === "fulfilled" ? timeline.value : undefined,
    sidecar: sidecar.status === "fulfilled" ? sidecar.value : undefined,
    packs: packs.status === "fulfilled" ? packs.value.packs ?? [] : [],
    userContext: context.status === "fulfilled" ? context.value.context : undefined,
    questions: questions.status === "fulfilled" ? questions.value : undefined,
    nextSteps: nextSteps.status === "fulfilled" ? nextSteps.value : undefined,
    actionLoop: actionLoop.status === "fulfilled" ? actionLoop.value : undefined,
    pilot: pilot.status === "fulfilled" ? pilot.value : undefined,
    failures,
    coreLoaded: [briefing, timeline, sidecar].some((result) => result.status === "fulfilled")
  };
}

export function useAppData(tab: TabId) {
  const [briefing, setBriefing] = useState<Briefing>();
  const [timeline, setTimeline] = useState<Timeline>();
  const [sidecar, setSidecar] = useState<Sidecar>();
  const [packs, setPacks] = useState<ConditionPack[]>([]);
  const [userContext, setUserContext] = useState<UserContext>();
  const [nextStepsData, setNextStepsData] = useState<NextStepsResponse>();
  const [actionLoop, setActionLoop] = useState<ActionLoopResponse>();
  const [actionLoopBusy, setActionLoopBusy] = useState(false);
  const [actionLoopError, setActionLoopError] = useState<string>();
  const [pilot, setPilot] = useState<PilotResponse>();
  const [pilotBusy, setPilotBusy] = useState(false);
  const [pilotError, setPilotError] = useState<string>();
  const [selectedPack, setSelectedPack] = useState("migraine");
  const [condition, setCondition] = useState<ConditionReport>();
  const [questions, setQuestions] = useState<Questions>();
  const [dataSources, setDataSources] = useState<DataSourcesResponse>();
  const [smart, setSmart] = useState<SmartAnalysis>();
  const [narrative, setNarrative] = useState<Narrative>();
  const [wave2Loading, setWave2Loading] = useState(false);
  const [error, setError] = useState<string>();
  const [fatalError, setFatalError] = useState<string>();
  const [partialErrors, setPartialErrors] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [reloadToken, setReloadToken] = useState(0);

  const retryInitial = useCallback(() => {
    setReloadToken((current) => current + 1);
  }, []);

  const refreshNextSteps = useCallback(async () => {
    const data = await getJson<NextStepsResponse>(
      `/api/next-steps?condition_id=${encodeURIComponent(selectedPack)}`
    );
    setNextStepsData(data);
  }, [selectedPack]);

  const refreshActionLoop = useCallback(async () => {
    const value = await getJson<ActionLoopResponse>("/api/action-loop");
    setActionLoop(value);
  }, []);

  const refreshPilot = useCallback(async () => {
    const value = await getJson<PilotResponse>("/api/pilot");
    setPilot(value);
  }, []);

  const mutateActionLoop = useCallback(async (path: string, body: unknown) => {
    setActionLoopBusy(true);
    setActionLoopError(undefined);
    try {
      const value = await postJson<ActionLoopResponse>(path, body);
      setActionLoop(value);
      await refreshPilot();
    } catch (reason: unknown) {
      setActionLoopError(reason instanceof Error ? reason.message : String(reason));
    } finally {
      setActionLoopBusy(false);
    }
  }, [refreshPilot]);

  const startActionLoop = useCallback(
    () => mutateActionLoop("/api/action-loop/start", {}),
    [mutateActionLoop]
  );

  const checkInActionLoop = useCallback(
    (status: "done" | "not_today") =>
      mutateActionLoop("/api/action-loop/check-in", { status }),
    [mutateActionLoop]
  );

  const closeActionLoop = useCallback(
    (helpfulnessRating: number) => mutateActionLoop("/api/action-loop/close", {
      decision: "reviewed",
      helpfulness_rating: helpfulnessRating,
    }),
    [mutateActionLoop]
  );

  const mutatePilot = useCallback(async (path: string, body: unknown = {}) => {
    setPilotBusy(true);
    setPilotError(undefined);
    try {
      const value = await postJson<PilotResponse>(path, body);
      setPilot(value);
    } catch (reason: unknown) {
      setPilotError(reason instanceof Error ? reason.message : String(reason));
    } finally {
      setPilotBusy(false);
    }
  }, []);

  const enrollPilot = useCallback(
    () => mutatePilot("/api/pilot/enroll", {
      local_health_data: true,
      real_personal_data: true,
      summary_export: true,
      non_diagnostic: true,
    }),
    [mutatePilot]
  );

  const withdrawPilot = useCallback(
    () => mutatePilot("/api/pilot/withdraw"),
    [mutatePilot]
  );

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setFatalError(undefined);
    setPartialErrors([]);

    loadInitialSnapshot()
      .then((snapshot) => {
        if (cancelled) return;
        setBriefing(snapshot.briefing);
        setTimeline(snapshot.timeline);
        setSidecar(snapshot.sidecar);
        setPacks(snapshot.packs);
        setSelectedPack(snapshot.packs[0]?.id ?? "migraine");
        setUserContext(snapshot.userContext);
        setQuestions(snapshot.questions);
        setNextStepsData(snapshot.nextSteps);
        setActionLoop(snapshot.actionLoop);
        setPilot(snapshot.pilot);
        if (!snapshot.coreLoaded) {
          setFatalError(
            "VitaSide could not read enough local data to build today’s brief. Make sure the local app is running, then try again."
          );
        } else {
          setPartialErrors(snapshot.failures);
        }
      })
      .catch((reason: unknown) => {
        if (!cancelled) {
          setFatalError(reason instanceof Error ? reason.message : String(reason));
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [reloadToken]);

  useEffect(() => {
    if (!selectedPack) return;
    let cancelled = false;
    setError(undefined);

    getJson<ConditionReport>(`/api/condition/${encodeURIComponent(selectedPack)}`)
      .then(async (data) => {
        if (cancelled) return;
        setCondition(data);
        await refreshNextSteps();
      })
      .catch((reason: unknown) => {
        if (!cancelled) setError(reason instanceof Error ? reason.message : String(reason));
      });

    return () => {
      cancelled = true;
    };
  }, [selectedPack, refreshNextSteps]);

  useEffect(() => {
    if (tab !== "datasources" && tab !== "smart") return;
    if (tab === "datasources" && dataSources) return;
    if (tab === "smart" && smart && narrative) return;

    let cancelled = false;
    setWave2Loading(true);
    setError(undefined);

    async function loadDeferredData() {
      if (tab === "datasources" && !dataSources) {
        const sources = await getJson<DataSourcesResponse>("/api/data-sources");
        if (!cancelled) setDataSources(sources);
      }
      if (tab === "smart" && (!smart || !narrative)) {
        const [smartData, narrativeData] = await Promise.all([
          smart ? Promise.resolve(smart) : getJson<SmartAnalysis>("/api/smart"),
          narrative
            ? Promise.resolve(narrative)
            : getJson<Narrative>("/api/narrative?locale=en")
        ]);
        if (!cancelled) {
          setSmart(smartData);
          setNarrative(narrativeData);
        }
      }
    }

    loadDeferredData()
      .catch((reason: unknown) => {
        if (!cancelled) setError(reason instanceof Error ? reason.message : String(reason));
      })
      .finally(() => {
        if (!cancelled) setWave2Loading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [tab, dataSources, smart, narrative]);

  return {
    briefing,
    timeline,
    sidecar,
    packs,
    userContext,
    setUserContext,
    nextStepsData,
    actionLoop,
    actionLoopBusy,
    actionLoopError,
    pilot,
    pilotBusy,
    pilotError,
    selectedPack,
    setSelectedPack,
    condition,
    questions,
    dataSources,
    smart,
    narrative,
    wave2Loading,
    error,
    fatalError,
    partialErrors,
    loading,
    retryInitial,
    refreshNextSteps,
    refreshActionLoop,
    refreshPilot,
    startActionLoop,
    checkInActionLoop,
    closeActionLoop,
    enrollPilot,
    withdrawPilot
  };
}
