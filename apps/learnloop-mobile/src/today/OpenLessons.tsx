// Lessons on the phone (the owner's Q5 of Dec 6): the phone serves no lesson until mobile V6, so its Today says which
// lesson is open and that it waits on the desktop. A read (lesson.open_lessons); one that fails, or a host without it,
// shows nothing and never blocks Today.
import { useEffect, useState } from "react";
import type { OpenLessonDto } from "@desktop/api/dto";
import { phone } from "../api/phone";

export const CONTINUE_ON_DESKTOP = "is open · continue it on your desktop.";

export function OpenLessonsOnDesktop() {
  const [lessons, setLessons] = useState<OpenLessonDto[]>([]);
  useEffect(() => {
    let cancelled = false;
    phone.lessonOpenLessons()
      .then((reply) => { if (!cancelled) setLessons(reply.lessons ?? []); })
      .catch(() => undefined);
    return () => { cancelled = true; };
  }, []);
  if (lessons.length === 0) return null;
  return (
    <div data-testid="open-lessons">
      {lessons.map((lesson) => (
        <div key={lesson.lessonId} className="card" data-testid="open-lesson">
          Your lesson on <strong>{lesson.title || "a topic"}</strong> {CONTINUE_ON_DESKTOP}
        </div>
      ))}
    </div>
  );
}
