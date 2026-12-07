// Lessons on the phone (the owner's Q5 of Dec 6): the phone serves no lesson until mobile V6, so its Today says which
// lesson is open and that it waits on the desktop. A read (lesson.open_lessons, which gives the phone only the title,
// and none for a lesson on a topic a begun check covers); one that fails, or a host without it, shows nothing and never
// blocks Today.
import { useEffect, useState } from "react";
import type { PhoneOpenLessonDto } from "@desktop/api/dto";
import { phone } from "../api/phone";

export const CONTINUE_ON_DESKTOP = "is open · continue it on your desktop.";
/** A lesson whose topic a check is waiting on: it names nothing. */
export const HELD_LESSON_LINE = "A lesson is open · continue it on your desktop.";

export function OpenLessonsOnDesktop() {
  const [lessons, setLessons] = useState<PhoneOpenLessonDto[]>([]);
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
      {lessons.map((lesson, index) => (
        lesson.held || !lesson.title
          ? <div key={index} className="card" data-testid="open-lesson" data-held="true">{HELD_LESSON_LINE}</div>
          : (
            <div key={index} className="card" data-testid="open-lesson">
              Your lesson on <strong>{lesson.title}</strong> {CONTINUE_ON_DESKTOP}
            </div>
          )
      ))}
    </div>
  );
}
