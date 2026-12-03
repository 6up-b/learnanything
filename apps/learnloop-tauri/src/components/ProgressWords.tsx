// Progress in words (P10): where the learner stands, in sentences, above Progress's map. The lines are
// app/progressWords.ts's; this component only reads the four sidecar answers they come from, each through the query
// cache so returning to Progress paints at once. A read that fails leaves its lines out: the others still show.
import { api } from "../api/client";
import { useCachedQuery } from "../api/useCachedQuery";
import { TAG } from "../api/queryTags";
import { primaryGoalOf, progressLines, readProgressSummary } from "../app/progressWords";
import { COLOR } from "./term";

export function ProgressWords() {
  const goals = useCachedQuery(["goals_list"], () => api.goalsList(), { tags: [TAG.goals] });
  const goal = goals.data ? primaryGoalOf(goals.data.goals) : null;
  const report = useCachedQuery(goal ? ["get_goal_report", goal.id] : null, () => api.getGoalReport(goal!.id), {
    tags: [TAG.goals]
  });
  const decay = useCachedQuery(["get_decay_pressure", null], () => api.getDecayPressure(null), { tags: [TAG.goals] });
  const summary = useCachedQuery(["knowledge_map_progress_summary", 7], () => api.knowledgeMapProgressSummary({ days: 7 }), {
    tags: [TAG.graph]
  });

  const loading = (goals.data === undefined && !goals.error) || (decay.data === undefined && !decay.error) ||
    (summary.data === undefined && !summary.error);
  if (loading) {
    return <div data-testid="progress-words" style={{ padding: "12px 16px", color: COLOR.textFaint, fontSize: 13 }}>Working out where you stand…</div>;
  }
  const lines = progressLines({
    summary: readProgressSummary(summary.data),
    decay: decay.data?.pressure ?? null,
    goal,
    atRisk: report.data?.report.atRisk ?? null
  });
  return (
    <div data-testid="progress-words" role="status" style={{ padding: "12px 16px", borderBottom: `1px solid ${COLOR.border}`, display: "grid", gap: 4, fontSize: 13, lineHeight: 1.5 }}>
      {lines.map((line) => (
        <div key={line.key} data-line={line.key} style={{ color: line.key === "fading" || line.key === "gap" ? COLOR.amber : COLOR.text }}>
          {line.text}
        </div>
      ))}
    </div>
  );
}
