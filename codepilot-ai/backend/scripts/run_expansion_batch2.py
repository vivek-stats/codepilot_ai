"""Run additional Docker executions for merge-two-sorted-lists, search-a-2d-matrix, longest-common-prefix, subsets."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
from app.catalog import get_problem
from app.runner import validate_solutions

SOLUTIONS = {
    "merge-two-sorted-lists": {
        "java": """
class Solution {
    public ListNode mergeTwoLists(ListNode list1, ListNode list2) {
        ListNode dummy = new ListNode(0);
        ListNode tail = dummy;
        while (list1 != null && list2 != null) {
            if (list1.val <= list2.val) {
                tail.next = list1;
                list1 = list1.next;
            } else {
                tail.next = list2;
                list2 = list2.next;
            }
            tail = tail.next;
        }
        tail.next = (list1 != null) ? list1 : list2;
        return dummy.next;
    }
}
""",
        "cpp": """
class Solution {
public:
    ListNode* mergeTwoLists(ListNode* list1, ListNode* list2) {
        ListNode dummy(0);
        ListNode* tail = &dummy;
        while (list1 && list2) {
            if (list1->val <= list2->val) {
                tail->next = list1;
                list1 = list1->next;
            } else {
                tail->next = list2;
                list2 = list2->next;
            }
            tail = tail->next;
        }
        tail->next = list1 ? list1 : list2;
        return dummy.next;
    }
};
""",
        "typescript": """
class Solution {
    mergeTwoLists(list1: ListNode | null, list2: ListNode | null): ListNode | null {
        const dummy = new ListNode(0);
        let tail = dummy;
        while (list1 !== null && list2 !== null) {
            if (list1.val <= list2.val) {
                tail.next = list1;
                list1 = list1.next;
            } else {
                tail.next = list2;
                list2 = list2.next;
            }
            tail = tail.next;
        }
        tail.next = list1 !== null ? list1 : list2;
        return dummy.next;
    }
}
""",
    },
    "search-a-2d-matrix": {
        "java": """
class Solution {
    public boolean searchMatrix(int[][] matrix, int target) {
        int m = matrix.length, n = matrix[0].length;
        int l = 0, r = m * n - 1;
        while (l <= r) {
            int mid = l + (r - l) / 2;
            int val = matrix[mid / n][mid % n];
            if (val == target) return true;
            if (val < target) l = mid + 1;
            else r = mid - 1;
        }
        return false;
    }
}
""",
        "cpp": """
#include <vector>
using namespace std;
class Solution {
public:
    bool searchMatrix(vector<vector<int>>& matrix, int target) {
        int m = matrix.size(), n = matrix[0].size();
        int l = 0, r = m * n - 1;
        while (l <= r) {
            int mid = l + (r - l) / 2;
            int val = matrix[mid / n][mid % n];
            if (val == target) return true;
            if (val < target) l = mid + 1;
            else r = mid - 1;
        }
        return false;
    }
};
""",
        "typescript": """
class Solution {
    searchMatrix(matrix: number[][], target: number): boolean {
        const m = matrix.length, n = matrix[0].length;
        let l = 0, r = m * n - 1;
        while (l <= r) {
            const mid = Math.floor(l + (r - l) / 2);
            const val = matrix[Math.floor(mid / n)][mid % n];
            if (val === target) return true;
            if (val < target) l = mid + 1;
            else r = mid - 1;
        }
        return false;
    }
}
""",
    },
    "longest-common-prefix": {
        "java": """
class Solution {
    public String longestCommonPrefix(String[] strs) {
        if (strs == null || strs.length == 0) return "";
        String prefix = strs[0];
        for (int i = 1; i < strs.length; i++) {
            while (strs[i].indexOf(prefix) != 0) {
                prefix = prefix.substring(0, prefix.length() - 1);
                if (prefix.isEmpty()) return "";
            }
        }
        return prefix;
    }
}
""",
        "cpp": """
#include <vector>
#include <string>
using namespace std;
class Solution {
public:
    string longestCommonPrefix(vector<string>& strs) {
        if (strs.empty()) return "";
        string prefix = strs[0];
        for (size_t i = 1; i < strs.size(); i++) {
            while (strs[i].find(prefix) != 0) {
                prefix = prefix.substr(0, prefix.length() - 1);
                if (prefix.empty()) return "";
            }
        }
        return prefix;
    }
};
""",
        "typescript": """
class Solution {
    longestCommonPrefix(strs: string[]): string {
        if (strs.length === 0) return "";
        let prefix = strs[0];
        for (let i = 1; i < strs.length; i++) {
            while (strs[i].indexOf(prefix) !== 0) {
                prefix = prefix.substring(0, prefix.length - 1);
                if (prefix === "") return "";
            }
        }
        return prefix;
    }
}
""",
    },
    "subsets": {
        "java": """
import java.util.*;
class Solution {
    public List<List<Integer>> subsets(int[] nums) {
        List<List<Integer>> result = new ArrayList<>();
        result.add(new ArrayList<>());
        for (int num : nums) {
            int n = result.size();
            for (int i = 0; i < n; i++) {
                List<Integer> sub = new ArrayList<>(result.get(i));
                sub.add(num);
                result.add(sub);
            }
        }
        return result;
    }
}
""",
        "cpp": """
#include <vector>
using namespace std;
class Solution {
public:
    vector<vector<int>> subsets(vector<int>& nums) {
        vector<vector<int>> result = {{}};
        for (int num : nums) {
            int n = result.size();
            for (int i = 0; i < n; i++) {
                vector<int> sub = result[i];
                sub.push_back(num);
                result.push_back(sub);
            }
        }
        return result;
    }
};
""",
        "typescript": """
class Solution {
    subsets(nums: number[]): number[][] {
        const result: number[][] = [[]];
        for (const num of nums) {
            const n = result.length;
            for (let i = 0; i < n; i++) {
                result.push([...result[i], num]);
            }
        }
        return result;
    }
}
""",
    },
}

for pid, lang_map in SOLUTIONS.items():
    prob = get_problem(pid)
    for lang, code in lang_map.items():
        res = validate_solutions(prob, {lang: {"code": code}})
        lres = res.get("languages", {}).get(lang, {})
        print(f"{pid} [{lang}]: {lres.get('status')} ({lres.get('tests_passed')}/{lres.get('tests_total')})")
