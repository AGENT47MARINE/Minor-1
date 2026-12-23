"""Keeps a person's number when the tracker briefly loses them.

Compares clothing colour, so two people dressed alike can be confused. It is a
simple aid, not biometric identification: no faces are used or stored.
"""
import cv2


class IdentityManager:
    # Set from a small check on 5 people: the same person under different size, light
    # and framing scored 0.68-0.80, different people at most 0.58. Re-check it on
    # footage from your own cameras.
    def __init__(self, memory_seconds=10, min_similarity=0.70):
        self.memory_seconds = memory_seconds
        self.min_similarity = min_similarity
        self.active = {}   # tracker id -> person number
        self.memory = {}   # person number -> [signature, last_seen]
        self.next_id = 1

    @staticmethod
    def _signature(image, box):
        x1, y1, x2, y2 = box[:4]
        h, w = y2 - y1, x2 - x1
        # Middle of the upper body: skips the head and most of the background.
        crop = image[max(y1 + int(0.2 * h), 0):y1 + int(0.5 * h),
                     max(x1 + int(0.25 * w), 0):x1 + int(0.75 * w)]
        if crop.shape[0] < 8 or crop.shape[1] < 8:
            return None
        hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1, 2], None, [12, 4, 6], [0, 180, 0, 256, 0, 256])
        return cv2.normalize(hist, None, 1, 0, cv2.NORM_L1)

    def assign(self, image, objects, now):
        """{tracker id: box} -> {person number: box}"""
        self.memory = {pid: m for pid, m in self.memory.items()
                       if now - m[1] <= self.memory_seconds}
        self.active = {tid: pid for tid, pid in self.active.items() if pid in self.memory}
        in_view = {self.active[tid] for tid in objects if tid in self.active}
        output = {}
        for tid, box in objects.items():
            signature = self._signature(image, box)
            pid = self.active.get(tid)
            if pid is None:
                pid = self._find_lost(signature, in_view)
                if pid is None:
                    pid, self.next_id = self.next_id, self.next_id + 1
                self.active = {t: p for t, p in self.active.items() if p != pid}
                self.active[tid] = pid
                in_view.add(pid)
            old = self.memory.get(pid, [None])[0]
            if signature is not None and old is not None:
                signature = 0.9 * old + 0.1 * signature
            self.memory[pid] = [signature if signature is not None else old, now]
            output[pid] = box
        return output

    def _find_lost(self, signature, in_view):
        if signature is None:
            return None
        best, best_score = None, self.min_similarity
        for pid, (known, _) in self.memory.items():
            if known is None or pid in in_view:
                continue
            score = 1 - cv2.compareHist(signature, known, cv2.HISTCMP_BHATTACHARYYA)
            if score > best_score:
                best, best_score = pid, score
        return best
