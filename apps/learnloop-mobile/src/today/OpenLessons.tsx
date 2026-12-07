// Lessons on the phone (the owner's Q5 of Dec 6): the phone serves no lesson until mobile V6, so its Today says which
// lesson is open and that it waits on the desktop. A read (lesson.open_lessons, which gives the phone only the title,
// and none for a lesson on a topic a begun check covers); one that fails, or a host without it, shows nothing and never
// blocks Today.
//
// A title shown is only as fresh as the read that named it: a check begun on the desktop since then may cover its
// topic. So the line is read again on the queue's invalidation (the signal that refreshes the phone's plan and its
// protection state) and whenever the page comes back to the foreground, and while that read is pending every line is
// the neutral one, never the earlier title.
import { useEffect } from "react";
import type { PhoneOpenLessonDto } from "@desktop/api/dto";
import { invalidate } from "@desktop/api/queryCache";
import { TAG } from "@desktop/api/queryTags";
import { useCachedQuery } from "@desktop/api/useCachedQuery";
import { phone } from "../api/phone";

export const CONTINUE_ON_DESKTOP = "is open · continue it on your desktop.";
/** A lesson whose topic a check is waiting on (or whose title is being read again): it names nothing. */
export const HELD_LESSON_LINE = "A lesson is open · continue it on your desktop.";

/** The open lessons' read: tagged with the queue, so the queue's invalidation reads it again. */
export const OPEN_LESSONS_KEY = ["lesson.open_lessons", "phone_today"] as const;

export function OpenLessonsOnDesktop() {
  const query = useCachedQuery<{ lessons: PhoneOpenLessonDto[] }>(OPEN_LESSONS_KEY, () => phone.lessonOpenLessons(),
                                                                  { tags: [TAG.queue] });
  useEffect(() => {
    // Back in the foreground: what was named before may be held now.
    const again = () => {
      if (document.visibilityState !== "hidden") invalidate({ key: OPEN_LESSONS_KEY });
    };
    document.addEventListener("visibilitychange", again);
    window.addEventListener("focus", again);
    return () => {
      document.removeEventListener("visibilitychange", again);
      window.removeEventListener("focus", again);
    };
  }, []);
  const lessons = query.error ? [] : query.data?.lessons ?? [];
  if (lessons.length === 0) return null;
  // Invalidated and being read again: the titles on hand may name a topic a check now covers.
  const unsure = query.refreshing;
  return (
    <div data-testid="open-lessons">
      {lessons.map((lesson, index) => (
        unsure || lesson.held || !lesson.title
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
