type Props = {
  onEnter: () => void;
};

const questions = [
  {
    question: "Does VitaSide diagnose health conditions?",
    answer:
      "No. VitaSide surfaces personal patterns for self-awareness and discussion. It does not diagnose, predict an outcome, or replace clinical care.",
  },
  {
    question: "Where does my health data go?",
    answer:
      "The working copy stays on your device. The public preview uses clearly labelled sample data, and the local app does not require a cloud health record.",
  },
  {
    question: "What makes a suggestion evidence-aware?",
    answer:
      "Every suggestion keeps its dated source, an evidence grade, and a plain-language limit. An observed relationship is never presented as proof of cause.",
  },
  {
    question: "Can I try it without sharing real data?",
    answer:
      "Yes. The sample brief is fully synthetic and cannot be enrolled in the private pilot or counted as personal evidence.",
  },
  {
    question: "What happens after I start a 7-day check?",
    answer:
      "You make one small, reversible change, record a daily yes or no, and review the result after seven days. Nothing is changed or sent automatically.",
  },
];

function OpenArrow() {
  return (
    <svg aria-hidden="true" viewBox="0 0 20 20">
      <path d="M5 15 15 5M8 5h7v7" />
    </svg>
  );
}

function EvidenceLandscape() {
  return (
    <figure className="promo-landscape" aria-labelledby="promo-landscape-caption">
      <svg className="promo-landscape-svg" viewBox="0 0 1440 410" role="img" aria-labelledby="promo-trace-title promo-trace-desc">
        <title id="promo-trace-title">Sample seven-day stress and sleep trace</title>
        <desc id="promo-trace-desc">
          A stress peak on Tuesday is followed by shorter sleep, leading to a small wind-down check for the next seven days.
        </desc>
        <defs>
          <linearGradient id="land" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#23473f" />
            <stop offset="1" stopColor="#102e29" />
          </linearGradient>
          <pattern id="printGrain" width="8" height="8" patternUnits="userSpaceOnUse">
            <circle cx="1" cy="2" r="0.55" fill="#d9e7dd" opacity="0.18" />
            <circle cx="6" cy="5" r="0.4" fill="#d9e7dd" opacity="0.12" />
          </pattern>
        </defs>

        <path
          className="promo-land"
          d="M0 278 C155 245 280 321 430 286 C583 250 665 170 825 213 C997 259 1118 224 1440 132 L1440 410 L0 410 Z"
          fill="url(#land)"
        />
        <path
          className="promo-land-grain"
          d="M0 278 C155 245 280 321 430 286 C583 250 665 170 825 213 C997 259 1118 224 1440 132 L1440 410 L0 410 Z"
          fill="url(#printGrain)"
        />

        <g className="promo-trace-grid" aria-hidden="true">
          <path d="M90 82V330M270 82V330M450 82V330M630 82V330M810 82V330M990 82V330M1170 82V330M1350 82V330" />
          <path d="M90 116H1350M90 196H1350M90 276H1350" />
        </g>

        <path
          className="promo-trace promo-trace-stress"
          d="M90 223 C150 218 210 222 270 211 S390 186 450 118 S570 206 630 211 S750 221 810 215 S930 203 990 205 S1110 219 1170 210 S1290 195 1350 200"
        />
        <path
          className="promo-trace promo-trace-sleep"
          d="M90 158 C150 152 210 149 270 154 S390 161 450 169 S570 239 630 247 S750 178 810 166 S930 155 990 159 S1110 154 1170 158 S1290 153 1350 151"
        />

        <g className="promo-trace-point promo-trace-point-stress">
          <circle cx="450" cy="118" r="7" />
          <circle cx="450" cy="118" r="14" />
        </g>
        <g className="promo-trace-point promo-trace-point-sleep">
          <circle cx="630" cy="247" r="7" />
          <circle cx="630" cy="247" r="14" />
        </g>

        <g className="promo-landscape-label promo-label-stress" transform="translate(330 34)">
          <text className="promo-label-date" x="0" y="0">TUE · SAMPLE NOTE</text>
          <text className="promo-label-title" x="0" y="28">High-stress day</text>
          <path d="M112 39 120 72" />
        </g>
        <g className="promo-landscape-label promo-label-sleep" transform="translate(664 286)">
          <text className="promo-label-date" x="0" y="0">WED · FOLLOWING MORNING</text>
          <text className="promo-label-title" x="0" y="28">Shorter sleep</text>
          <path d="M-20 -14 -31 -28" />
        </g>

        <g className="promo-days" aria-hidden="true">
          <text x="90" y="365">MON</text>
          <text x="270" y="365">TUE</text>
          <text x="450" y="365">WED</text>
          <text x="630" y="365">THU</text>
          <text x="810" y="365">FRI</text>
          <text x="990" y="365">SAT</text>
          <text x="1170" y="365">SUN</text>
        </g>
      </svg>

      <figcaption id="promo-landscape-caption" className="promo-landscape-caption">
        <span><i className="promo-key stress" /> Stress</span>
        <span><i className="promo-key sleep" /> Sleep</span>
        <strong>Observed sequence, not proof of cause</strong>
      </figcaption>
    </figure>
  );
}

export function PromoPage({ onEnter }: Props) {
  return (
    <div className="promo-page">
      <header className="promo-top" id="top">
        <nav className="promo-nav" aria-label="VitaSide introduction">
          <a className="promo-brand" href="#top" aria-label="VitaSide home">
            <span className="promo-brand-mark" aria-hidden="true"><i /><i /><i /></span>
            <span>VitaSide</span>
          </a>

          <div className="promo-nav-links">
            <a href="#how-it-works">How it works</a>
            <a href="#privacy">Privacy</a>
            <a href="#questions">Questions</a>
          </div>

          <button className="promo-nav-action" type="button" onClick={onEnter}>
            Sample brief <OpenArrow />
          </button>
        </nav>

        <section className="promo-hero" aria-labelledby="promo-title">
          <div className="promo-hero-mast">
            <h1 id="promo-title" aria-label="Your health data, made useful today.">
              <span>Your health data,</span>{" "}
              <span>made useful today.</span>
            </h1>
            <div className="promo-hero-intro">
              <p>VitaSide turns scattered notes and signals into one grounded observation and one small next step.</p>
              <button className="promo-primary-action" type="button" onClick={onEnter}>
                Open the sample brief <OpenArrow />
              </button>
              <small>Sample data. No account. Nothing uploaded.</small>
            </div>
          </div>

          <EvidenceLandscape />
        </section>
      </header>

      <main className="promo-main">
        <section className="promo-loop" id="how-it-works" aria-labelledby="promo-loop-title">
          <div className="promo-loop-heading">
            <h2 id="promo-loop-title"><span>An answer needs</span>{" "}<span>an honest path.</span></h2>
            <p>No mystery score. No diagnosis. Each step stays visible, so you can decide whether the suggestion deserves your attention.</p>
          </div>

          <ol className="promo-loop-steps">
            <li>
              <span>01</span>
              <h3>Notice</h3>
              <p>A dated pattern appears across your own notes and signals.</p>
            </li>
            <li>
              <span>02</span>
              <h3>Show the basis</h3>
              <p>VitaSide keeps the source, evidence grade, and uncertainty beside the claim.</p>
            </li>
            <li>
              <span>03</span>
              <h3>Try one thing</h3>
              <p>A small, reversible check replaces a vague list of health tips.</p>
            </li>
            <li>
              <span>04</span>
              <h3>Review</h3>
              <p>One tap a day creates a result you can keep, discard, or discuss.</p>
            </li>
          </ol>
        </section>

        <section className="promo-boundary" aria-labelledby="promo-boundary-title">
          <div className="promo-boundary-statement">
            <h2 id="promo-boundary-title"><span>The limit belongs</span>{" "}<span>beside the insight.</span></h2>
            <p>Confidence comes from showing what the data can support, not from sounding certain.</p>
          </div>

          <div className="promo-observation" aria-label="Example evidence boundary">
            <div className="promo-observation-index" aria-hidden="true">90<br /><small>days</small></div>
            <div className="promo-observation-copy">
              <span>Sample observation</span>
              <h3>High-stress days were followed by poorer sleep.</h3>
              <p>Your notes show a next-night difference. A seven-day check can make the pattern easier to discuss without assuming causality.</p>
            </div>
            <dl className="promo-observation-facts">
              <div>
                <dt>Basis</dt>
                <dd>Dated personal signal</dd>
              </div>
              <div>
                <dt>Confidence</dt>
                <dd>Supported observation</dd>
              </div>
              <div>
                <dt>Boundary</dt>
                <dd>Not causal or diagnostic</dd>
              </div>
            </dl>
          </div>
        </section>

        <section className="promo-privacy" id="privacy" aria-labelledby="promo-privacy-title">
          <div className="promo-privacy-title">
            <h2 id="promo-privacy-title"><span>Private is</span>{" "}<span>how it works.</span></h2>
            <p>Your working health record stays where you put it. The public demo never pretends its sample data belongs to you.</p>
          </div>

          <div className="promo-privacy-ledger">
            <div>
              <strong>0</strong>
              <span>cloud uploads required</span>
            </div>
            <div>
              <strong>Local</strong>
              <span>processing by default</span>
            </div>
            <div>
              <strong>Logged</strong>
              <span>scoped sidecar access</span>
            </div>
          </div>

          <p className="promo-privacy-note">Real paths, medical files, journals, and pilot state stay out of the public build.</p>
        </section>

        <section className="promo-faq" id="questions" aria-labelledby="promo-faq-title">
          <div className="promo-faq-heading">
            <h2 id="promo-faq-title"><span>Ask before</span>{" "}<span>you trust.</span></h2>
            <p>Short answers, including where VitaSide stops.</p>
          </div>

          <div className="promo-faq-list">
            {questions.map((item, index) => (
              <details key={item.question} className="promo-faq-item" open={index === 0}>
                <summary>
                  <span className="promo-faq-number">{String(index + 1).padStart(2, "0")}</span>
                  <span className="promo-faq-question">{item.question}</span>
                  <span className="promo-faq-toggle" aria-hidden="true" />
                </summary>
                <p>{item.answer}</p>
              </details>
            ))}
          </div>
        </section>
      </main>

      <footer className="promo-footer">
        <div className="promo-footer-copy">
          <strong>One observation. One action. Your decision.</strong>
          <p>VitaSide is a personal evidence assistant, not a medical diagnosis service.</p>
        </div>
        <button className="promo-footer-action" type="button" onClick={onEnter}>
          Inspect the sample brief <OpenArrow />
        </button>
        <span className="promo-footer-brand">VitaSide</span>
      </footer>
    </div>
  );
}
