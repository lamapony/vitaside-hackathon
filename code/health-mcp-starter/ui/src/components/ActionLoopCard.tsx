import { useState } from "react";
import { Check, Clock, Info, Lock, RotateCcw, SearchCheck } from "lucide-react";

import type { ActionLoopResponse } from "../api";


type Props = {
  state?: ActionLoopResponse;
  busy?: boolean;
  error?: string;
  onStart: () => void | Promise<void>;
  onCheckIn: (status: "done" | "not_today") => void | Promise<void>;
  onClose: (helpfulnessRating: number) => void | Promise<void>;
  onOpenSources?: () => void;
};

function sentenceCase(value?: string) {
  if (!value) return "Personal signal";
  return value.charAt(0).toUpperCase() + value.slice(1);
}

function Evidence({ date, quote }: { date?: string; quote?: string }) {
  if (!date || !quote) return null;
  return (
    <details className="daily-focus-evidence">
      <summary><SearchCheck size={14} /> Dated source · {date}</summary>
      <blockquote>“{quote}”</blockquote>
    </details>
  );
}

function Boundary({ children }: { children: React.ReactNode }) {
  return (
    <div className="daily-focus-boundary">
      <Info size={15} aria-hidden="true" />
      <p><strong>Evidence boundary</strong>{children}</p>
    </div>
  );
}

export function ActionLoopCard({
  state,
  busy = false,
  error,
  onStart,
  onCheckIn,
  onClose,
  onOpenSources,
}: Props) {
  const [helpfulnessRating, setHelpfulnessRating] = useState<number>();
  const active = state?.active;
  const recommendation = state?.recommendation;

  if (!state || (!active && !recommendation)) {
    return (
      <section className="action-loop-card daily-focus empty" aria-label="Today’s personal observation">
        <div className="action-loop-kicker">
          <span>Today’s focus</span>
          <span className="action-loop-private"><Lock size={12} /> Local only</span>
        </div>
        <div className="daily-focus-empty-copy">
          <SearchCheck size={22} />
          <div>
            <h2>No safe action yet</h2>
            <p>VitaSide needs a readable dated note and a reversible action before it suggests a personal check.</p>
          </div>
        </div>
        {onOpenSources && (
          <button type="button" className="secondary" onClick={onOpenSources}>Review connected data</button>
        )}
        <Boundary>Not enough evidence is a valid result. VitaSide will not fill the gap with a generic health tip.</Boundary>
      </section>
    );
  }

  if (!active && recommendation) {
    return (
      <section className="action-loop-card daily-focus" aria-label="Today’s personal observation">
        <div className="action-loop-kicker">
          <span>Today’s focus</span>
          <span className="action-loop-private"><Lock size={12} /> Local only</span>
        </div>

        <div className="daily-focus-grid">
          <div className="daily-focus-observation">
            <p className="daily-focus-label">What VitaSide noticed</p>
            <h2>{recommendation.headline}</h2>
            <p className="action-loop-detail">{recommendation.detail}</p>
            <div className="daily-focus-confidence">
              <span className="pill action-loop-grade">{sentenceCase(recommendation.evidence.grade)}</span>
              <span>Observed pattern · not causal</span>
            </div>
            <Evidence date={recommendation.evidence.date} quote={recommendation.evidence.quote} />
          </div>

          <div className="daily-focus-action-panel">
            <p className="daily-focus-label">One thing to try today</p>
            <p className="action-loop-action">{recommendation.action}</p>
            <div className="daily-focus-outcome" aria-label="Seven days, one check-in per day, then review">
              <span>7 days</span><span>1 tap a day</span><span>Review at the end</span>
            </div>
            {error && <p className="action-loop-error" role="alert">{error}</p>}
            {recommendation.eligible ? (
              <button type="button" className="primary action-loop-primary" disabled={busy} onClick={onStart}>
                <Clock size={16} /> {busy ? "Starting…" : "Start private 7-day check"}
              </button>
            ) : (
              <p className="action-loop-reason">{recommendation.reason}</p>
            )}
            <p className="daily-focus-control-note">Nothing is shared, changed, or sent automatically.</p>
            <details className="daily-focus-next">
              <summary>What happens next</summary>
              <ol className="daily-focus-plan">
                <li><span>1</span><p><strong>Try it when relevant</strong>Keep your normal care and routine.</p></li>
                <li><span>7</span><p><strong>Check in once a day</strong>Done or not today is enough.</p></li>
                <li><Check size={14} /><p><strong>Review, then decide</strong>Rate whether the check helped.</p></li>
              </ol>
            </details>
          </div>
        </div>

        <Boundary>{state.disclaimer}</Boundary>
      </section>
    );
  }

  if (!active) return null;
  const recordedToday = active.today_checkin;
  const reviewDue = active.status === "review_due";

  return (
    <section className="action-loop-card daily-focus active" aria-label="Active personal observation">
      <div className="action-loop-kicker">
        <span>{reviewDue ? "Ready to review" : `Today · day ${active.day_number} of 7`}</span>
        <span className="action-loop-private"><Lock size={12} /> Local only</span>
      </div>

      <div className="daily-focus-grid active-grid">
        <div className="daily-focus-observation">
          <p className="daily-focus-label">What you are checking</p>
          <h2>{active.headline}</h2>
          <Evidence date={active.evidence.date} quote={active.evidence.quote} />
          <div className="action-loop-progress" aria-label={`${active.recorded_days} of 7 daily check-ins recorded`}>
            {Array.from({ length: 7 }, (_, index) => (
              <span key={index} className={index < active.recorded_days ? "recorded" : ""} />
            ))}
          </div>
          <div className="action-loop-progress-label">
            <span>{active.recorded_days}/7 check-ins</span>
            <span>Review {active.review_on}</span>
          </div>
        </div>

        <div className="daily-focus-action-panel">
          <p className="daily-focus-label">Today’s small action</p>
          <p className="action-loop-action">{active.action}</p>
          <p className="action-loop-prompt">{recordedToday ? "Today is recorded. You can change the answer." : active.prompt}</p>
          {error && <p className="action-loop-error" role="alert">{error}</p>}

          <div className="action-loop-controls" aria-label="Today’s check-in">
            <button
              type="button"
              className={recordedToday?.status === "done" ? "primary compact" : "secondary compact"}
              aria-pressed={recordedToday?.status === "done"}
              disabled={busy}
              onClick={() => onCheckIn("done")}
            >
              <Check size={15} /> Done today
            </button>
            <button
              type="button"
              className={recordedToday?.status === "not_today" ? "secondary compact selected" : "secondary compact"}
              aria-pressed={recordedToday?.status === "not_today"}
              disabled={busy}
              onClick={() => onCheckIn("not_today")}
            >
              Not today
            </button>
          </div>

          {reviewDue ? (
            <div className="action-loop-rating">
              <fieldset>
                <legend>Did this help you decide what to do next?</legend>
                <div className="action-loop-rating-options">
                  {[1, 2, 3, 4, 5].map((rating) => (
                    <button
                      key={rating}
                      type="button"
                      className={helpfulnessRating === rating ? "selected" : ""}
                      aria-label={`${rating} out of 5`}
                      aria-pressed={helpfulnessRating === rating}
                      disabled={busy}
                      onClick={() => setHelpfulnessRating(rating)}
                    >
                      {rating}
                    </button>
                  ))}
                </div>
              </fieldset>
              <button
                type="button"
                className="action-loop-review"
                disabled={busy || helpfulnessRating === undefined}
                onClick={() => helpfulnessRating && onClose(helpfulnessRating)}
              >
                <RotateCcw size={14} /> Finish and save rating
              </button>
            </div>
          ) : (
            <p className="daily-focus-control-note">Check in once today. Review only after the seven-day window.</p>
          )}
        </div>
      </div>

      <Boundary>{state.disclaimer}</Boundary>
    </section>
  );
}
