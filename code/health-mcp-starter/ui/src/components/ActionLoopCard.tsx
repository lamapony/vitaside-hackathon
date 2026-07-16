import { useState } from "react";
import { Check, Clock, Lock, RotateCcw } from "lucide-react";

import type { ActionLoopResponse } from "../api";


type Props = {
  state?: ActionLoopResponse;
  busy?: boolean;
  error?: string;
  onStart: () => void | Promise<void>;
  onCheckIn: (status: "done" | "not_today") => void | Promise<void>;
  onClose: (helpfulnessRating: number) => void | Promise<void>;
};

function Evidence({ date, quote }: { date?: string; quote?: string }) {
  if (!date || !quote) return null;
  return (
    <blockquote className="action-loop-evidence">
      <span>{date}</span>
      “{quote}”
    </blockquote>
  );
}

export function ActionLoopCard({ state, busy = false, error, onStart, onCheckIn, onClose }: Props) {
  const [helpfulnessRating, setHelpfulnessRating] = useState<number>();
  if (!state) return null;
  const active = state.active;
  const recommendation = state.recommendation;

  if (!active && !recommendation) return null;

  if (!active && recommendation) {
    return (
      <section className="action-loop-card" aria-label="Personal observation">
        <div className="action-loop-kicker">
          <span>Evidence → action</span>
          <span className="action-loop-private"><Lock size={12} /> Local only</span>
        </div>
        <h2>{recommendation.eligible ? "A small observation for this week" : "Evidence check"}</h2>
        <p className="action-loop-action">{recommendation.action}</p>
        <span className="pill action-loop-grade">{recommendation.evidence.grade}</span>
        <p className="action-loop-detail">{recommendation.detail}</p>
        <Evidence date={recommendation.evidence.date} quote={recommendation.evidence.quote} />
        {!recommendation.eligible && <p className="action-loop-reason">{recommendation.reason}</p>}
        {error && <p className="action-loop-error" role="alert">{error}</p>}
        {recommendation.eligible && (
          <button type="button" className="primary action-loop-primary" disabled={busy} onClick={onStart}>
            <Clock size={15} /> {busy ? "Starting…" : "Start private 7-day observation"}
          </button>
        )}
        <p className="action-loop-disclaimer">{state.disclaimer}</p>
      </section>
    );
  }

  if (!active) return null;
  const recordedToday = active.today_checkin;
  const reviewDue = active.status === "review_due";

  return (
    <section className="action-loop-card active" aria-label="Active personal observation">
      <div className="action-loop-kicker">
        <span>{reviewDue ? "Review due" : `Day ${active.day_number} of 7`}</span>
        <span className="action-loop-private"><Lock size={12} /> Local only</span>
      </div>
      <h2>Today’s small action</h2>
      <p className="action-loop-action">{active.action}</p>

      <div className="action-loop-progress" aria-label={`${active.recorded_days} of 7 daily check-ins recorded`}>
        {Array.from({ length: 7 }, (_, index) => (
          <span key={index} className={index < active.recorded_days ? "recorded" : ""} />
        ))}
      </div>
      <div className="action-loop-progress-label">
        <span>{active.recorded_days}/7 check-ins</span>
        <span>{active.completed_days} done</span>
      </div>

      <Evidence date={active.evidence.date} quote={active.evidence.quote} />
      <p className="action-loop-prompt">{active.prompt}</p>
      {error && <p className="action-loop-error" role="alert">{error}</p>}

      <div className="action-loop-controls">
        <button
          type="button"
          className={recordedToday?.status === "done" ? "primary compact" : "secondary compact"}
          disabled={busy}
          onClick={() => onCheckIn("done")}
        >
          <Check size={15} /> Done today
        </button>
        <button
          type="button"
          className={recordedToday?.status === "not_today" ? "secondary compact selected" : "secondary compact"}
          disabled={busy}
          onClick={() => onCheckIn("not_today")}
        >
          Not today
        </button>
      </div>

      {reviewDue ? (
        <div className="action-loop-rating">
          <fieldset>
            <legend>Did this observation help you decide what to do next?</legend>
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
        <p className="action-loop-review-date">Review the pattern on {active.review_on}.</p>
      )}
      <p className="action-loop-disclaimer">{state.disclaimer}</p>
    </section>
  );
}
