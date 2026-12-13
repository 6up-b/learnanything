// Lessons on the phone: the phone serves no lesson, so its Today says which
// lesson is open and that it waits on the desktop. A read (lesson.open_lessons, which gives the phone only the title,
// and none for a lesson on a topic a begun check covers); one that fails, or a host without it, shows nothing and never
// blocks Today.
//
// A title shown is only as fresh as the read that named it: a check begun on the desktop since then may cover its
// topic. So the line is read again on the queue's invalidation (the signal that refreshes the phone's plan and its
// protection state) and whenever the page comes back to the foreground, and while that read is pending every line is
// the neutral one, never the earlier title.
//
// A lesson that answered after the learner last had it on the desktop's screen says it has a new reply, and where to
// read it: the phone opens no lesson, and phone activity does not count as having it on screen, so there is no button
// and no promise that reading here would change anything. The same freshness rule holds for this claim: while the line
// is read again it is the neutral one, and a read that fails shows nothing, so a reply read since on the desktop (or a
// check begun since on its topic) is never announced from an earlier answer. A held lesson never says it (the host
// sends no new-reply flag for one, and the row does not trust a stray one beside `held`): inviting the learner to read
// it could turn the begun check into practice.
import { useState } from "react";
import type { PhoneOpenLessonDto } from "@desktop/api/dto";
import { invalidate, isStale, peek } from "@desktop/api/queryCache";
import { TAG } from "@desktop/api/queryTags";
import { useCachedQuery } from "@desktop/api/useCachedQuery";
import { NEW_REPLY_LEAD, NEW_REPLY_TAIL, READ_IT_ON_YOUR_DESKTOP } from "@desktop/copy/lessonReplies";
import { phone } from "../api/phone";
import { useForegroundReturn } from "../shell/foregroundReturn";

export const CONTINUE_ON_DESKTOP = "is open · continue it on your desktop.";
/** A lesson whose topic a check is waiting on (or whose title is being read again): it names nothing. */
export const HELD_LESSON_LINE = "A lesson is open · continue it on your desktop.";

/** The open lessons' read: tagged with the queue, so the queue's invalidation reads it again. */
export const OPEN_LESSONS_KEY = ["lesson.open_lessons", "phone_today"] as const;

export function OpenLessonsOnDesktop() {
  // Today shown again over an answer cached earlier (another tab and back) reads it again first, and it counts as
  // being read again: a reply read on the desktop meanwhile must not be announced from the cached answer. Marked
  // before the read below starts, so the mount makes one read, not two.
  useState(() => invalidate({ key: OPEN_LESSONS_KEY }));
  const query = useCachedQuery<{ lessons: PhoneOpenLessonDto[] }>(OPEN_LESSONS_KEY, () => phone.lessonOpenLessons(),
                                                                  { tags: [TAG.queue] });
  // Back in the foreground: what was named before may be held now, or its reply read on the desktop.
  useForegroundReturn(() => invalidate({ key: OPEN_LESSONS_KEY }));
  const lessons = query.error ? [] : query.data?.lessons ?? [];
  if (lessons.length === 0) return null;
  // Invalidated and not yet read again: the titles on hand may name a topic a check now covers, or announce a reply
  // already read. Judged by the invalidation itself, not by a read being on its way, which only starts after the first
  // paint: the first render after Today comes back already says nothing it cannot stand behind.
  const unsure = isStale(peek(OPEN_LESSONS_KEY), Infinity);
  return (
    <div data-testid="open-lessons">
      {lessons.map((lesson, index) => (
        unsure || lesson.held || !lesson.title
          ? <div key={index} className="card" data-testid="open-lesson" data-held="true">{HELD_LESSON_LINE}</div>
          : lesson.newReply === true
            ? (
              <div key={index} className="card" data-testid="open-lesson" data-new-reply="true">
                {NEW_REPLY_LEAD} <strong>{lesson.title}</strong> {NEW_REPLY_TAIL} {READ_IT_ON_YOUR_DESKTOP}
              </div>
            )
            : (
              <div key={index} className="card" data-testid="open-lesson">
                Your lesson on <strong>{lesson.title}</strong> {CONTINUE_ON_DESKTOP}
              </div>
            )
      ))}
    </div>
  );
}
