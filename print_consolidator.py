import heapq
import time
import random
from typing import List, Optional, Tuple


class JobNode:
    """Represents a single print job in a Singly Linked List."""
    __slots__ = ("job_id", "dept_code", "timestamp", "seq_num", "next")

    def __init__(self, job_id: str, dept_code: str, timestamp: int, seq_num: int = 0):
        self.job_id = job_id
        self.dept_code = dept_code
        self.timestamp = timestamp
        self.seq_num = seq_num  # Preserves FIFO order within the same department
        self.next: Optional["JobNode"] = None

    def __repr__(self) -> str:
        return f"{self.job_id}(t={self.timestamp})"


def build_department_queue(dept_code: str, jobs_data: List[Tuple[str, int]]) -> Optional[JobNode]:
    """
    Helper to construct a Singly Linked List for a single department.
    Assigns sequential arrival indices (0, 1, 2...) to guarantee intra-department tie stability.
    """
    dummy = JobNode("DUMMY", dept_code, -1)
    tail = dummy
    for idx, (job_id, timestamp) in enumerate(jobs_data):
        node = JobNode(job_id=job_id, dept_code=dept_code, timestamp=timestamp, seq_num=idx)
        tail.next = node
        tail = node
    return dummy.next


def format_linked_list(head: Optional[JobNode], max_display: int = 25) -> str:
    """Formats a linked list cleanly for console output."""
    if not head:
        return "[EMPTY]"
    items = []
    curr = head
    count = 0
    while curr:
        if count < max_display:
            items.append(f"{curr.job_id}")
        curr = curr.next
        count += 1
    result = " -> ".join(items)
    if count > max_display:
        result += f" -> ... ({count - max_display} more)"
    return result


class PrintQueueConsolidator:
    """
    Merges K sorted department linked lists into one master timeline in O(N log K) time.
    Tie-Breaking Order:
      1. Ascending timestamp
      2. Lexicographical department code ('A' before 'B')
      3. Original arrival order within the same department (seq_num)
    """

    def consolidate(
        self,
        department_queues: List[Tuple[str, Optional[JobNode]]],
        verbose: bool = True
    ) -> Tuple[Optional[JobNode], dict]:
        total_received = 0
        empty_queues = 0

        # Audit incoming queues without modifying pointers yet
        for _, head in department_queues:
            if head is None:
                empty_queues += 1
            else:
                curr = head
                while curr:
                    total_received += 1
                    curr = curr.next

        if verbose:
            print("=" * 65)
            print("INPUT DEPARTMENT QUEUES")
            print("=" * 65)
            for dept_code, head in department_queues:
                print(f"Dept {dept_code:<4}: {format_linked_list(head)}")

        # Min-Heap stores composite tuples: (timestamp, dept_code, seq_num, node)
        # Python compares tuples element-by-element, enforcing our exact tie-break rules!
        min_heap: List[Tuple[int, str, int, JobNode]] = []

        start_time = time.perf_counter()

        # Step 1: Push the head node of every non-empty department queue into the Min-Heap
        for _, head in department_queues:
            if head is not None:
                heapq.heappush(min_heap, (head.timestamp, head.dept_code, head.seq_num, head))

        # Step 2: Dummy Head (Sentinel) setup for O(1) tail attachment
        dummy = JobNode("DUMMY", "", -1)
        tail = dummy
        total_produced = 0

        # Step 3: Extract earliest job, stitch onto master list, and advance that dept's pointer
        while min_heap:
            _, _, _, winner_node = heapq.heappop(min_heap)

            # Advance pointer in the winner's original list before relinking
            next_in_dept = winner_node.next
            winner_node.next = None  # Detach cleanly

            # Stitch winner onto the merged timeline
            tail.next = winner_node
            tail = winner_node
            total_produced += 1

            # Push the next node from the same department into the heap
            if next_in_dept is not None:
                heapq.heappush(
                    min_heap,
                    (next_in_dept.timestamp, next_in_dept.dept_code, next_in_dept.seq_num, next_in_dept)
                )

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0

        # Data integrity guarantee
        assert total_received == total_produced, (
            f"Data Loss Detected! Received {total_received}, Produced {total_produced}"
        )

        report = {
            "departments_count": len(department_queues),
            "empty_queues": empty_queues,
            "jobs_received": total_received,
            "jobs_produced": total_produced,
            "merge_time_ms": round(elapsed_ms, 3),
        }

        if verbose:
            print("\n" + "=" * 65)
            print("CONSOLIDATED MASTER PRINT TIMELINE")
            print("=" * 65)
            print(format_linked_list(dummy.next))
            print("\n" + "-" * 65)
            print("MERGE AUDIT REPORT")
            print("-" * 65)
            print(f"Departments Processed : {report['departments_count']} (Empty: {report['empty_queues']})")
            print(f"Total Jobs Received   : {report['jobs_received']}")
            print(f"Total Jobs Produced   : {report['jobs_produced']}")
            print(f"Integrity Status      : PASS (0 jobs lost or altered)")
            print(f"Merge Execution Time  : {report['merge_time_ms']} ms")
            print("=" * 65 + "\n")

        return dummy.next, report


# =====================================================================
# TEST SUITE & DEMONSTRATION
# =====================================================================
def run_all_tests():
    consolidator = PrintQueueConsolidator()

    print("\n>>> TEST 1: Prompt Illustrative Example")
    q_a = build_department_queue("A", [("A2", 2), ("A7", 7), ("A9", 9)])
    q_b = build_department_queue("B", [("B1", 1), ("B7", 7)])
    q_c = build_department_queue("C", [("C3", 3), ("C10", 10)])
    merged, _ = consolidator.consolidate([("A", q_a), ("B", q_b), ("C", q_c)])
    assert format_linked_list(merged) == "B1 -> A2 -> C3 -> A7 -> B7 -> A9 -> C10"

    print("\n>>> TEST 2: Unseen Inputs with Empty Queues & Multi-Level Ties")
    # Tests:
    # - Empty queues (D and F)
    # - Cross-department ties at t=5 (C5, A5, E5 -> ordered A5, C5, E5)
    # - Same-department duplicate timestamps at t=5 (A5_first before A5_second)
    # - Uneven queue sizes
    q_c2 = build_department_queue("C", [("C5", 5), ("C12", 12)])
    q_d2 = build_department_queue("D", [])  # Empty queue
    q_a2 = build_department_queue("A", [("A5_1st", 5), ("A5_2nd", 5), ("A8", 8)])
    q_e2 = build_department_queue("E", [("E2", 2), ("E5", 5)])
    q_f2 = build_department_queue("F", [])  # Empty queue
    merged2, rep2 = consolidator.consolidate([
        ("C", q_c2), ("D", q_d2), ("A", q_a2), ("E", q_e2), ("F", q_f2)
    ])
    expected_t2 = "E2 -> A5_1st -> A5_2nd -> C5 -> E5 -> A8 -> C12"
    assert format_linked_list(merged2) == expected_t2
    assert rep2["jobs_received"] == rep2["jobs_produced"] == 7

    print("\n>>> TEST 3: All Empty Queues Edge Case")
    merged3, rep3 = consolidator.consolidate([("X", None), ("Y", None)], verbose=False)
    assert merged3 is None and rep3["jobs_received"] == 0 and rep3["jobs_produced"] == 0
    print("All-empty test passed cleanly (0 jobs received, 0 produced).\n")

    print("\n>>> TEST 4: Scaling & Complexity Demonstration (Up to 200 Depts / 100,000 Jobs)")
    print("Demonstrating O(N log K) growth with fixed N = 100,000 total jobs across varying K:\n")
    print(f"{'Departments (K)':<18} | {'Total Jobs (N)':<16} | {'Merge Time (ms)':<16} | {'Status'}")
    print("-" * 68)

    total_jobs = 100_000
    for k in [5, 25, 100, 200]:
        # Distribute 100,000 jobs evenly across K sorted department queues
        jobs_per_dept = total_jobs // k
        dept_queues = []
        for d_idx in range(k):
            dept_code = f"D{d_idx:03d}"
            curr_t = random.randint(1, 10)
            raw_jobs = []
            for j in range(jobs_per_dept):
                curr_t += random.randint(0, 3)  # Includes frequent timestamp ties (0 increment)
                raw_jobs.append((f"{dept_code}_J{j}", curr_t))
            dept_queues.append((dept_code, build_department_queue(dept_code, raw_jobs)))

        _, perf_report = consolidator.consolidate(dept_queues, verbose=False)
        print(
            f"{k:<18} | {perf_report['jobs_produced']:<16} | "
            f"{perf_report['merge_time_ms']:<16} | PASS"
        )


if __name__ == "__main__":
    run_all_tests()