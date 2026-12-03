"""Official LeetCode Problem Catalog with Full Method Metadata and Deterministic Test Cases."""
from __future__ import annotations

from typing import Any

PROBLEMS: list[dict[str, Any]] = [
    {
        "id": "two-sum",
        "title": "Two Sum",
        "difficulty": "Easy",
        "topics": ["Array", "Hash Table"],
        "description": "Given an integer array nums and an integer target, return indices of two numbers that add up to target. Assume exactly one solution and do not use the same element twice.",
        "examples": "nums = [2,7,11,15], target = 9 -> [0,1]",
        "constraints": "2 <= nums.length <= 10^4; values and target are integers.",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "twoSum",
        "parameters": [{"name": "nums", "type": "int[]"}, {"name": "target", "type": "int"}],
        "return_type": "int[]",
        "structure": "primitive_array",
        "comparison_strategy": "unordered_list",
        "order_agnostic": True,
        "test_cases": [
            {"inputs": {"nums": [2, 7, 11, 15], "target": 9}, "expected": [0, 1]},
            {"inputs": {"nums": [3, 2, 4], "target": 6}, "expected": [1, 2]},
            {"inputs": {"nums": [3, 3], "target": 6}, "expected": [0, 1]},
        ],
    },
    {
        "id": "valid-parentheses",
        "title": "Valid Parentheses",
        "difficulty": "Easy",
        "topics": ["String", "Stack"],
        "description": "Given a string containing only (), {}, and [], determine whether the input string is valid. Brackets must close in the correct order. Use a stack.",
        "examples": "s = '([])' -> true; s = '(]' -> false",
        "constraints": "1 <= s.length <= 10^4.",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "isValid",
        "parameters": [{"name": "s", "type": "string"}],
        "return_type": "bool",
        "structure": "string",
        "comparison_strategy": "exact",
        "test_cases": [
            {"inputs": {"s": "()"}, "expected": True},
            {"inputs": {"s": "()[]{}"}, "expected": True},
            {"inputs": {"s": "(]"}, "expected": False},
            {"inputs": {"s": "([)]"}, "expected": False},
            {"inputs": {"s": "{[]}"}, "expected": True},
        ],
    },
    {
        "id": "best-time-buy-sell-stock",
        "title": "Best Time to Buy and Sell Stock",
        "difficulty": "Easy",
        "topics": ["Array", "Dynamic Programming"],
        "description": "Given prices where prices[i] is the price of a stock on day i, return the maximum profit from one buy and one later sell. Return 0 if no profit is possible.",
        "examples": "prices = [7,1,5,3,6,4] -> 5",
        "constraints": "1 <= prices.length <= 10^5.",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "maxProfit",
        "parameters": [{"name": "prices", "type": "int[]"}],
        "return_type": "int",
        "structure": "primitive_array",
        "comparison_strategy": "exact",
        "test_cases": [
            {"inputs": {"prices": [7, 1, 5, 3, 6, 4]}, "expected": 5},
            {"inputs": {"prices": [7, 6, 4, 3, 1]}, "expected": 0},
            {"inputs": {"prices": [2, 4, 1]}, "expected": 2},
        ],
    },
    {
        "id": "binary-search",
        "title": "Binary Search",
        "difficulty": "Easy",
        "topics": ["Array", "Binary Search"],
        "description": "Given a sorted array of distinct integers and a target, return its index or -1 if it is absent. Target complexity should be O(log n).",
        "examples": "nums = [-1,0,3,5,9,12], target = 9 -> 4",
        "constraints": "1 <= nums.length <= 10^4.",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "search",
        "parameters": [{"name": "nums", "type": "int[]"}, {"name": "target", "type": "int"}],
        "return_type": "int",
        "structure": "primitive_array",
        "comparison_strategy": "exact",
        "test_cases": [
            {"inputs": {"nums": [-1, 0, 3, 5, 9, 12], "target": 9}, "expected": 4},
            {"inputs": {"nums": [-1, 0, 3, 5, 9, 12], "target": 2}, "expected": -1},
            {"inputs": {"nums": [5], "target": 5}, "expected": 0},
        ],
    },
    {
        "id": "climbing-stairs",
        "title": "Climbing Stairs",
        "difficulty": "Easy",
        "topics": ["Math", "Dynamic Programming", "Memoization"],
        "description": "You are climbing a staircase. It takes n steps to reach the top. Each time you can climb 1 or 2 steps. In how many distinct ways can you climb to the top?",
        "examples": "n = 2 -> 2; n = 3 -> 3",
        "constraints": "1 <= n <= 45",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "climbStairs",
        "parameters": [{"name": "n", "type": "int"}],
        "return_type": "int",
        "structure": "primitive_array",
        "comparison_strategy": "exact",
        "test_cases": [
            {"inputs": {"n": 2}, "expected": 2},
            {"inputs": {"n": 3}, "expected": 3},
            {"inputs": {"n": 1}, "expected": 1},
            {"inputs": {"n": 4}, "expected": 5},
            {"inputs": {"n": 5}, "expected": 8},
        ],
    },
    {
        "id": "maximum-subarray",
        "title": "Maximum Subarray",
        "difficulty": "Medium",
        "topics": ["Array", "Divide and Conquer", "Dynamic Programming"],
        "description": "Given an integer array nums, find the subarray with the largest sum, and return its sum.",
        "examples": "nums = [-2,1,-3,4,-1,2,1,-5,4] -> 6",
        "constraints": "1 <= nums.length <= 10^5; -10^4 <= nums[i] <= 10^4",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "maxSubArray",
        "parameters": [{"name": "nums", "type": "int[]"}],
        "return_type": "int",
        "structure": "primitive_array",
        "comparison_strategy": "exact",
        "test_cases": [
            {"inputs": {"nums": [-2, 1, -3, 4, -1, 2, 1, -5, 4]}, "expected": 6},
            {"inputs": {"nums": [1]}, "expected": 1},
            {"inputs": {"nums": [5, 4, -1, 7, 8]}, "expected": 23},
            {"inputs": {"nums": [-1, -2, -3]}, "expected": -1},
        ],
    },
    {
        "id": "coin-change",
        "title": "Coin Change",
        "difficulty": "Medium",
        "topics": ["Array", "Dynamic Programming", "Breadth-First Search"],
        "description": "You are given an integer array coins representing coins of different denominations and an integer amount representing a total amount of money. Return the fewest number of coins that you need to make up that amount. If that amount of money cannot be made up by any combination of the coins, return -1.",
        "examples": "coins = [1,2,5], amount = 11 -> 3; coins = [2], amount = 3 -> -1; coins = [1], amount = 0 -> 0",
        "constraints": "1 <= coins.length <= 12; 1 <= coins[i] <= 2^31 - 1; 0 <= amount <= 10^4",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "coinChange",
        "parameters": [{"name": "coins", "type": "int[]"}, {"name": "amount", "type": "int"}],
        "return_type": "int",
        "structure": "primitive_array",
        "comparison_strategy": "exact",
        "test_cases": [
            {"inputs": {"coins": [1, 2, 5], "amount": 11}, "expected": 3},
            {"inputs": {"coins": [2], "amount": 3}, "expected": -1},
            {"inputs": {"coins": [1], "amount": 0}, "expected": 0},
            {"inputs": {"coins": [1], "amount": 1}, "expected": 1},
            {"inputs": {"coins": [1], "amount": 2}, "expected": 2},
        ],
    },
    {
        "id": "longest-substring-without-repeating",
        "title": "Longest Substring Without Repeating Characters",
        "difficulty": "Medium",
        "topics": ["Hash Table", "String", "Sliding Window"],
        "description": "Given a string s, find the length of the longest substring without repeating characters.",
        "examples": "s = 'abcabcbb' -> 3; s = 'bbbbb' -> 1; s = 'pwwkew' -> 3",
        "constraints": "0 <= s.length <= 5 * 10^4",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "lengthOfLongestSubstring",
        "parameters": [{"name": "s", "type": "string"}],
        "return_type": "int",
        "structure": "string",
        "comparison_strategy": "exact",
        "test_cases": [
            {"inputs": {"s": "abcabcbb"}, "expected": 3},
            {"inputs": {"s": "bbbbb"}, "expected": 1},
            {"inputs": {"s": "pwwkew"}, "expected": 3},
            {"inputs": {"s": ""}, "expected": 0},
            {"inputs": {"s": " "}, "expected": 1},
        ],
    },
    {
        "id": "product-except-self",
        "title": "Product of Array Except Self",
        "difficulty": "Medium",
        "topics": ["Array", "Prefix Sum"],
        "description": "Given an integer array nums, return an array answer such that answer[i] is equal to the product of all the elements of nums except nums[i]. Do not use division and solve in O(n).",
        "examples": "nums = [1,2,3,4] -> [24,12,8,6]",
        "constraints": "2 <= nums.length <= 10^5",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "productExceptSelf",
        "parameters": [{"name": "nums", "type": "int[]"}],
        "return_type": "int[]",
        "structure": "primitive_array",
        "comparison_strategy": "exact",
        "test_cases": [
            {"inputs": {"nums": [1, 2, 3, 4]}, "expected": [24, 12, 8, 6]},
            {"inputs": {"nums": [-1, 1, 0, -3, 3]}, "expected": [0, 0, 9, 0, 0]},
        ],
    },
    {
        "id": "search-in-rotated-sorted-array",
        "title": "Search in Rotated Sorted Array",
        "difficulty": "Medium",
        "topics": ["Array", "Binary Search"],
        "description": "Given a rotated sorted array of distinct integers and a target value, return the index of target if it is in nums, or -1 if it is not in nums. Solve in O(log n).",
        "examples": "nums = [4,5,6,7,0,1,2], target = 0 -> 4",
        "constraints": "1 <= nums.length <= 5000",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "search",
        "parameters": [{"name": "nums", "type": "int[]"}, {"name": "target", "type": "int"}],
        "return_type": "int",
        "structure": "primitive_array",
        "comparison_strategy": "exact",
        "test_cases": [
            {"inputs": {"nums": [4, 5, 6, 7, 0, 1, 2], "target": 0}, "expected": 4},
            {"inputs": {"nums": [4, 5, 6, 7, 0, 1, 2], "target": 3}, "expected": -1},
            {"inputs": {"nums": [1], "target": 0}, "expected": -1},
        ],
    },
    {
        "id": "number-of-islands",
        "title": "Number of Islands",
        "difficulty": "Medium",
        "topics": ["Array", "DFS", "BFS", "Union Find", "Matrix"],
        "description": "Given an m x n 2D binary grid grid which represents a map of '1's (land) and '0's (water), return the number of islands.",
        "examples": "grid with 4 islands -> 4",
        "constraints": "m == grid.length; n == grid[i].length; 1 <= m, n <= 300.",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "numIslands",
        "parameters": [{"name": "grid", "type": "char[][]"}],
        "return_type": "int",
        "structure": "matrix",
        "comparison_strategy": "exact",
        "test_cases": [
            {
                "inputs": {
                    "grid": [
                        ["1", "1", "0", "0", "0"],
                        ["1", "1", "0", "0", "0"],
                        ["0", "0", "1", "0", "0"],
                        ["0", "0", "0", "1", "1"],
                    ]
                },
                "expected": 3,
            },
            {
                "inputs": {
                    "grid": [
                        ["1", "1", "1", "1", "0"],
                        ["1", "1", "0", "1", "0"],
                        ["1", "1", "0", "0", "0"],
                        ["0", "0", "0", "0", "0"],
                    ]
                },
                "expected": 1,
            },
            {
                "inputs": {
                    "grid": [
                        ["0", "0", "0"],
                        ["0", "0", "0"],
                        ["0", "0", "0"],
                    ]
                },
                "expected": 0,
            },
            {
                "inputs": {
                    "grid": [["1"]]
                },
                "expected": 1,
            },
            {
                "inputs": {
                    "grid": []
                },
                "expected": 0,
            },
            {
                "inputs": {
                    "grid": [
                        ["1", "0"],
                        ["0", "1"],
                    ]
                },
                "expected": 2,
            },
        ],
    },
    # -------------------------------------------------------------------------
    # STAGE 9: LINKED LIST ADAPTER SUITE
    # -------------------------------------------------------------------------
    {
        "id": "reverse-linked-list",
        "title": "Reverse Linked List",
        "difficulty": "Easy",
        "topics": ["Linked List", "Recursion"],
        "description": "Given the head of a singly linked list, reverse the list, and return the reversed list.",
        "examples": "head = [1,2,3,4,5] -> [5,4,3,2,1]",
        "constraints": "The number of nodes in the list is the range [0, 5000]. -5000 <= Node.val <= 5000",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "reverseList",
        "parameters": [{"name": "head", "type": "ListNode"}],
        "return_type": "ListNode",
        "structure": "linked_list",
        "comparison_strategy": "linked_list_equality",
        "test_cases": [
            {"inputs": {"head": [1, 2, 3, 4, 5]}, "expected": [5, 4, 3, 2, 1]},
            {"inputs": {"head": [1, 2]}, "expected": [2, 1]},
            {"inputs": {"head": []}, "expected": []},
        ],
    },
    {
        "id": "merge-two-sorted-lists",
        "title": "Merge Two Sorted Lists",
        "difficulty": "Easy",
        "topics": ["Linked List", "Recursion"],
        "description": "You are given the heads of two sorted linked lists list1 and list2. Merge the two lists into one sorted list. The list should be made by splicing together the nodes of the first two lists. Return the head of the merged linked list.",
        "examples": "list1 = [1,2,4], list2 = [1,3,4] -> [1,1,2,3,4,4]",
        "constraints": "The number of nodes in both lists is in the range [0, 50]. -100 <= Node.val <= 100",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "mergeTwoLists",
        "parameters": [{"name": "list1", "type": "ListNode"}, {"name": "list2", "type": "ListNode"}],
        "return_type": "ListNode",
        "structure": "linked_list",
        "comparison_strategy": "linked_list_equality",
        "test_cases": [
            {"inputs": {"list1": [1, 2, 4], "list2": [1, 3, 4]}, "expected": [1, 1, 2, 3, 4, 4]},
            {"inputs": {"list1": [], "list2": []}, "expected": []},
            {"inputs": {"list1": [], "list2": [0]}, "expected": [0]},
        ],
    },
    {
        "id": "add-two-numbers",
        "title": "Add Two Numbers",
        "difficulty": "Medium",
        "topics": ["Linked List", "Math", "Recursion"],
        "description": "You are given two non-empty linked lists representing two non-negative integers. The digits are stored in reverse order, and each of their nodes contains a single digit. Add the two numbers and return the sum as a linked list.",
        "examples": "l1 = [2,4,3], l2 = [5,6,4] -> [7,0,8]",
        "constraints": "The number of nodes in each linked list is in the range [1, 100]. 0 <= Node.val <= 9",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "addTwoNumbers",
        "parameters": [{"name": "l1", "type": "ListNode"}, {"name": "l2", "type": "ListNode"}],
        "return_type": "ListNode",
        "structure": "linked_list",
        "comparison_strategy": "linked_list_equality",
        "test_cases": [
            {"inputs": {"l1": [2, 4, 3], "l2": [5, 6, 4]}, "expected": [7, 0, 8]},
            {"inputs": {"l1": [0], "l2": [0]}, "expected": [0]},
            {"inputs": {"l1": [9, 9, 9, 9, 9, 9, 9], "l2": [9, 9, 9, 9]}, "expected": [8, 9, 9, 9, 0, 0, 0, 1]},
        ],
    },
    # -------------------------------------------------------------------------
    # STAGE 9: BINARY TREE ADAPTER SUITE
    # -------------------------------------------------------------------------
    {
        "id": "maximum-depth-of-binary-tree",
        "title": "Maximum Depth of Binary Tree",
        "difficulty": "Easy",
        "topics": ["Tree", "Depth-First Search", "Breadth-First Search", "Binary Tree"],
        "description": "Given the root of a binary tree, return its maximum depth. A binary tree's maximum depth is the number of nodes along the longest path from the root node down to the farthest leaf node.",
        "examples": "root = [3,9,20,null,null,15,7] -> 3",
        "constraints": "The number of nodes in the tree is in the range [0, 10^4]. -100 <= Node.val <= 100",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "maxDepth",
        "parameters": [{"name": "root", "type": "TreeNode"}],
        "return_type": "int",
        "structure": "binary_tree",
        "comparison_strategy": "exact",
        "test_cases": [
            {"inputs": {"root": [3, 9, 20, None, None, 15, 7]}, "expected": 3},
            {"inputs": {"root": [1, None, 2]}, "expected": 2},
            {"inputs": {"root": []}, "expected": 0},
        ],
    },
    {
        "id": "invert-binary-tree",
        "title": "Invert Binary Tree",
        "difficulty": "Easy",
        "topics": ["Tree", "Depth-First Search", "Breadth-First Search", "Binary Tree"],
        "description": "Given the root of a binary tree, invert the tree, and return its root.",
        "examples": "root = [4,2,7,1,3,6,9] -> [4,7,2,9,6,3,1]",
        "constraints": "The number of nodes in the tree is in the range [0, 100]. -100 <= Node.val <= 100",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "invertTree",
        "parameters": [{"name": "root", "type": "TreeNode"}],
        "return_type": "TreeNode",
        "structure": "binary_tree",
        "comparison_strategy": "tree_equality",
        "test_cases": [
            {"inputs": {"root": [4, 2, 7, 1, 3, 6, 9]}, "expected": [4, 7, 2, 9, 6, 3, 1]},
            {"inputs": {"root": [2, 1, 3]}, "expected": [2, 3, 1]},
            {"inputs": {"root": []}, "expected": []},
        ],
    },
    {
        "id": "same-tree",
        "title": "Same Tree",
        "difficulty": "Easy",
        "topics": ["Tree", "Depth-First Search", "Breadth-First Search", "Binary Tree"],
        "description": "Given the roots of two binary trees p and q, write a function to check if they are the same or not. Two binary trees are considered the same if they are structurally identical, and the nodes have the same value.",
        "examples": "p = [1,2,3], q = [1,2,3] -> true; p = [1,2], q = [1,null,2] -> false",
        "constraints": "The number of nodes in both trees is in the range [0, 100].",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "isSameTree",
        "parameters": [{"name": "p", "type": "TreeNode"}, {"name": "q", "type": "TreeNode"}],
        "return_type": "bool",
        "structure": "binary_tree",
        "comparison_strategy": "exact",
        "test_cases": [
            {"inputs": {"p": [1, 2, 3], "q": [1, 2, 3]}, "expected": True},
            {"inputs": {"p": [1, 2], "q": [1, None, 2]}, "expected": False},
            {"inputs": {"p": [1, 2, 1], "q": [1, 1, 2]}, "expected": False},
        ],
    },
    # -------------------------------------------------------------------------
    # STAGE 9: GRAPH ADAPTER SUITE
    # -------------------------------------------------------------------------
    {
        "id": "clone-graph",
        "title": "Clone Graph",
        "difficulty": "Medium",
        "topics": ["Hash Table", "Depth-First Search", "Breadth-First Search", "Graph"],
        "description": "Given a reference of a node in a connected undirected graph, return a deep copy (clone) of the graph. Each node in the graph contains a value (int) and a list (List[Node]) of its neighbors.",
        "examples": "adjList = [[2,4],[1,3],[2,4],[1,3]] -> [[2,4],[1,3],[2,4],[1,3]]",
        "constraints": "The number of nodes in the graph is in the range [0, 100]. 1 <= Node.val <= 100",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "cloneGraph",
        "parameters": [{"name": "node", "type": "Node"}],
        "return_type": "Node",
        "structure": "graph",
        "comparison_strategy": "graph_isomorphism",
        "test_cases": [
            {"inputs": {"node": [[2, 4], [1, 3], [2, 4], [1, 3]]}, "expected": [[2, 4], [1, 3], [2, 4], [1, 3]]},
            {"inputs": {"node": [[]]}, "expected": [[]]},
            {"inputs": {"node": []}, "expected": []},
        ],
    },
    {
        "id": "course-schedule",
        "title": "Course Schedule",
        "difficulty": "Medium",
        "topics": ["Depth-First Search", "Breadth-First Search", "Graph", "Topological Sort"],
        "description": "There are a total of numCourses courses you have to take, labeled from 0 to numCourses - 1. You are given an array prerequisites where prerequisites[i] = [ai, bi] indicates that you must take bi first if you want to take ai. Return true if you can finish all courses. Otherwise, return false.",
        "examples": "numCourses = 2, prerequisites = [[1,0]] -> true; numCourses = 2, prerequisites = [[1,0],[0,1]] -> false",
        "constraints": "1 <= numCourses <= 2000; 0 <= prerequisites.length <= 5000",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "canFinish",
        "parameters": [{"name": "numCourses", "type": "int"}, {"name": "prerequisites", "type": "int[][]"}],
        "return_type": "bool",
        "structure": "graph",
        "comparison_strategy": "exact",
        "test_cases": [
            {"inputs": {"numCourses": 2, "prerequisites": [[1, 0]]}, "expected": True},
            {"inputs": {"numCourses": 2, "prerequisites": [[1, 0], [0, 1]]}, "expected": False},
        ],
    },
    # -------------------------------------------------------------------------
    # STAGE 9: MATRIX & IN-PLACE MUTATION SUITE
    # -------------------------------------------------------------------------
    {
        "id": "spiral-matrix",
        "title": "Spiral Matrix",
        "difficulty": "Medium",
        "topics": ["Array", "Matrix", "Simulation"],
        "description": "Given an m x n matrix, return all elements of the matrix in spiral order.",
        "examples": "matrix = [[1,2,3],[4,5,6],[7,8,9]] -> [1,2,3,6,9,8,7,4,5]",
        "constraints": "m == matrix.length; n == matrix[i].length; 1 <= m, n <= 10",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "spiralOrder",
        "parameters": [{"name": "matrix", "type": "int[][]"}],
        "return_type": "int[]",
        "structure": "matrix",
        "comparison_strategy": "exact",
        "test_cases": [
            {"inputs": {"matrix": [[1, 2, 3], [4, 5, 6], [7, 8, 9]]}, "expected": [1, 2, 3, 6, 9, 8, 7, 4, 5]},
            {"inputs": {"matrix": [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]}, "expected": [1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7]},
        ],
    },
    {
        "id": "set-matrix-zeroes",
        "title": "Set Matrix Zeroes",
        "difficulty": "Medium",
        "topics": ["Array", "Hash Table", "Matrix"],
        "description": "Given an m x n integer matrix matrix, if an element is 0, set its entire row and column to 0's. You must do it in place.",
        "examples": "matrix = [[1,1,1],[1,0,1],[1,1,1]] -> [[1,0,1],[0,0,0],[1,0,1]]",
        "constraints": "m == matrix.length; n == matrix[0].length; 1 <= m, n <= 200",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "setZeroes",
        "parameters": [{"name": "matrix", "type": "int[][]", "is_mutation_target": True}],
        "return_type": "void",
        "structure": "in_place_matrix",
        "comparison_strategy": "in_place_mutation",
        "in_place_param_index": 0,
        "test_cases": [
            {"inputs": {"matrix": [[1, 1, 1], [1, 0, 1], [1, 1, 1]]}, "expected": [[1, 0, 1], [0, 0, 0], [1, 0, 1]]},
            {"inputs": {"matrix": [[0, 1, 2, 0], [3, 4, 5, 2], [1, 3, 1, 5]]}, "expected": [[0, 0, 0, 0], [0, 4, 5, 0], [0, 3, 1, 0]]},
        ],
    },
    {
        "id": "remove-duplicates-from-sorted-array",
        "title": "Remove Duplicates from Sorted Array",
        "difficulty": "Easy",
        "topics": ["Array", "Two Pointers"],
        "description": "Given an integer array nums sorted in non-decreasing order, remove the duplicates in-place such that each unique element appears only once. Return the number of unique elements k, and modify nums such that the first k elements contain the unique elements.",
        "examples": "nums = [1,1,2] -> k = 2, nums = [1,2,_]",
        "constraints": "1 <= nums.length <= 3 * 10^4",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "removeDuplicates",
        "parameters": [{"name": "nums", "type": "int[]", "is_mutation_target": True}],
        "return_type": "int",
        "structure": "in_place_array",
        "comparison_strategy": "in_place_slice",
        "in_place_param_index": 0,
        "returns_length_for_slice": True,
        "test_cases": [
            {"inputs": {"nums": [1, 1, 2]}, "expected": [1, 2]},
            {"inputs": {"nums": [0, 0, 1, 1, 1, 2, 2, 3, 3, 4]}, "expected": [0, 1, 2, 3, 4]},
        ],
    },
    # -------------------------------------------------------------------------
    # STAGE 9: INTERVALS & UNORDERED & FLOATING POINT SUITE
    # -------------------------------------------------------------------------
    {
        "id": "merge-intervals",
        "title": "Merge Intervals",
        "difficulty": "Medium",
        "topics": ["Array", "Sorting"],
        "description": "Given an array of intervals where intervals[i] = [starti, endi], merge all overlapping intervals, and return an array of the non-overlapping intervals that cover all the intervals in the input.",
        "examples": "intervals = [[1,3],[2,6],[8,10],[15,18]] -> [[1,6],[8,10],[15,18]]",
        "constraints": "1 <= intervals.length <= 10^4; intervals[i].length == 2",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "merge",
        "parameters": [{"name": "intervals", "type": "int[][]"}],
        "return_type": "int[][]",
        "structure": "interval",
        "comparison_strategy": "exact",
        "test_cases": [
            {"inputs": {"intervals": [[1, 3], [2, 6], [8, 10], [15, 18]]}, "expected": [[1, 6], [8, 10], [15, 18]]},
            {"inputs": {"intervals": [[1, 4], [4, 5]]}, "expected": [[1, 5]]},
        ],
    },
    {
        "id": "group-anagrams",
        "title": "Group Anagrams",
        "difficulty": "Medium",
        "topics": ["Array", "Hash Table", "String", "Sorting"],
        "description": "Given an array of strings strs, group the anagrams together. You can return the answer in any order.",
        "examples": "strs = ['eat','tea','tan','ate','nat','bat'] -> [['bat'],['nat','tan'],['ate','eat','tea']]",
        "constraints": "1 <= strs.length <= 10^4; 0 <= strs[i].length <= 100",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "groupAnagrams",
        "parameters": [{"name": "strs", "type": "string[]"}],
        "return_type": "string[][]",
        "structure": "custom",
        "comparison_strategy": "unordered_matrix",
        "test_cases": [
            {
                "inputs": {"strs": ["eat", "tea", "tan", "ate", "nat", "bat"]},
                "expected": [["bat"], ["nat", "tan"], ["ate", "eat", "tea"]],
            },
            {"inputs": {"strs": [""]}, "expected": [[""]]},
            {"inputs": {"strs": ["a"]}, "expected": [["a"]]},
        ],
    },
    {
        "id": "median-of-two-sorted-arrays",
        "title": "Median of Two Sorted Arrays",
        "difficulty": "Hard",
        "topics": ["Array", "Binary Search", "Divide and Conquer"],
        "description": "Given two sorted arrays nums1 and nums2 of size m and n respectively, return the median of the two sorted arrays. The overall run time complexity should be O(log (m+n)).",
        "examples": "nums1 = [1,3], nums2 = [2] -> 2.0; nums1 = [1,2], nums2 = [3,4] -> 2.5",
        "constraints": "nums1.length == m; nums2.length == n; 0 <= m, n <= 1000",
        "starter_languages": ["python", "java", "cpp", "typescript"],
        "function_name": "findMedianSortedArrays",
        "parameters": [{"name": "nums1", "type": "int[]"}, {"name": "nums2", "type": "int[]"}],
        "return_type": "float",
        "structure": "primitive_array",
        "comparison_strategy": "float_tolerance",
        "float_tolerance": 1e-5,
        "test_cases": [
            {"inputs": {"nums1": [1, 3], "nums2": [2]}, "expected": 2.0},
            {"inputs": {"nums1": [1, 2], "nums2": [3, 4]}, "expected": 2.5},
        ],
    },
    {
        "id": "maximum-depth-of-n-ary-tree",
        "title": "Maximum Depth of N-ary Tree",
        "difficulty": "Easy",
        "topics": [
                "Tree",
                "Depth-First Search",
                "Breadth-First Search"
        ],
        "description": "Given an n-ary tree, find its maximum depth. The maximum depth is the number of nodes along the longest path from the root node down to the farthest leaf node.",
        "examples": "root = [1,None,3,2,4,None,5,6] -> 3",
        "constraints": "The total number of nodes is in the range [0, 10^4].",
        "starter_languages": [
                "python",
                "java",
                "cpp",
                "typescript"
        ],
        "function_name": "maxDepth",
        "parameters": [
                {
                        "name": "root",
                        "type": "Node"
                }
        ],
        "return_type": "int",
        "structure": "nary_tree",
        "comparison_strategy": "exact",
        "test_cases": [
                {
                        "inputs": {
                                "root": [
                                        1,
                                        None,
                                        3,
                                        2,
                                        4,
                                        None,
                                        5,
                                        6
                                ]
                        },
                        "expected": 3
                },
                {
                        "inputs": {
                                "root": []
                        },
                        "expected": 0
                },
                {
                        "inputs": {
                                "root": [
                                        1,
                                        None,
                                        2,
                                        3,
                                        4,
                                        5,
                                        None,
                                        None,
                                        6,
                                        7,
                                        None,
                                        8,
                                        None,
                                        9,
                                        10,
                                        None,
                                        None,
                                        11,
                                        None,
                                        12,
                                        None,
                                        13,
                                        None,
                                        None,
                                        14
                                ]
                        },
                        "expected": 5
                }
        ]
},
    {
        "id": "middle-of-the-linked-list",
        "title": "Middle of the Linked List",
        "difficulty": "Easy",
        "topics": [
                "Linked List",
                "Two Pointers"
        ],
        "description": "Given the head of a singly linked list, return the middle node of the linked list. If there are two middle nodes, return the second middle node.",
        "examples": "head = [1,2,3,4,5] -> [3,4,5]",
        "constraints": "The number of nodes in the list is in the range [1, 100].",
        "starter_languages": [
                "python",
                "java",
                "cpp",
                "typescript"
        ],
        "function_name": "middleNode",
        "parameters": [
                {
                        "name": "head",
                        "type": "ListNode"
                }
        ],
        "return_type": "ListNode",
        "structure": "linked_list",
        "comparison_strategy": "linked_list_equality",
        "test_cases": [
                {
                        "inputs": {
                                "head": [
                                        1,
                                        2,
                                        3,
                                        4,
                                        5
                                ]
                        },
                        "expected": [
                                3,
                                4,
                                5
                        ]
                },
                {
                        "inputs": {
                                "head": [
                                        1,
                                        2,
                                        3,
                                        4,
                                        5,
                                        6
                                ]
                        },
                        "expected": [
                                4,
                                5,
                                6
                        ]
                },
                {
                        "inputs": {
                                "head": [
                                        1
                                ]
                        },
                        "expected": [
                                1
                        ]
                }
        ]
},
    {
        "id": "remove-nth-node-from-end",
        "title": "Remove Nth Node From End of List",
        "difficulty": "Medium",
        "topics": [
                "Linked List",
                "Two Pointers"
        ],
        "description": "Given the head of a linked list, remove the nth node from the end of the list and return its head.",
        "examples": "head = [1,2,3,4,5], n = 2 -> [1,2,3,5]",
        "constraints": "The number of nodes in the list is sz. 1 <= sz <= 30. 1 <= n <= sz.",
        "starter_languages": [
                "python",
                "java",
                "cpp",
                "typescript"
        ],
        "function_name": "removeNthFromEnd",
        "parameters": [
                {
                        "name": "head",
                        "type": "ListNode"
                },
                {
                        "name": "n",
                        "type": "int"
                }
        ],
        "return_type": "ListNode",
        "structure": "linked_list",
        "comparison_strategy": "linked_list_equality",
        "test_cases": [
                {
                        "inputs": {
                                "head": [
                                        1,
                                        2,
                                        3,
                                        4,
                                        5
                                ],
                                "n": 2
                        },
                        "expected": [
                                1,
                                2,
                                3,
                                5
                        ]
                },
                {
                        "inputs": {
                                "head": [
                                        1
                                ],
                                "n": 1
                        },
                        "expected": []
                },
                {
                        "inputs": {
                                "head": [
                                        1,
                                        2
                                ],
                                "n": 1
                        },
                        "expected": [
                                1
                        ]
                }
        ]
},
    {
        "id": "diameter-of-binary-tree",
        "title": "Diameter of Binary Tree",
        "difficulty": "Easy",
        "topics": [
                "Tree",
                "Depth-First Search",
                "Binary Tree"
        ],
        "description": "Given the root of a binary tree, return the length of the diameter of the tree. The diameter is the length of the longest path between any two nodes in a tree.",
        "examples": "root = [1,2,3,4,5] -> 3",
        "constraints": "The number of nodes in the tree is in the range [1, 10^4].",
        "starter_languages": [
                "python",
                "java",
                "cpp",
                "typescript"
        ],
        "function_name": "diameterOfBinaryTree",
        "parameters": [
                {
                        "name": "root",
                        "type": "TreeNode"
                }
        ],
        "return_type": "int",
        "structure": "binary_tree",
        "comparison_strategy": "exact",
        "test_cases": [
                {
                        "inputs": {
                                "root": [
                                        1,
                                        2,
                                        3,
                                        4,
                                        5
                                ]
                        },
                        "expected": 3
                },
                {
                        "inputs": {
                                "root": [
                                        1,
                                        2
                                ]
                        },
                        "expected": 1
                }
        ]
},
    {
        "id": "symmetric-tree",
        "title": "Symmetric Tree",
        "difficulty": "Easy",
        "topics": [
                "Tree",
                "Depth-First Search",
                "Breadth-First Search",
                "Binary Tree"
        ],
        "description": "Given the root of a binary tree, check whether it is a mirror of itself (i.e., symmetric around its center).",
        "examples": "root = [1,2,2,3,4,4,3] -> True",
        "constraints": "The number of nodes in the tree is in the range [1, 1000].",
        "starter_languages": [
                "python",
                "java",
                "cpp",
                "typescript"
        ],
        "function_name": "isSymmetric",
        "parameters": [
                {
                        "name": "root",
                        "type": "TreeNode"
                }
        ],
        "return_type": "bool",
        "structure": "binary_tree",
        "comparison_strategy": "exact",
        "test_cases": [
                {
                        "inputs": {
                                "root": [
                                        1,
                                        2,
                                        2,
                                        3,
                                        4,
                                        4,
                                        3
                                ]
                        },
                        "expected": True
                },
                {
                        "inputs": {
                                "root": [
                                        1,
                                        2,
                                        2,
                                        None,
                                        3,
                                        None,
                                        3
                                ]
                        },
                        "expected": False
                }
        ]
},
    {
        "id": "insert-interval",
        "title": "Insert Interval",
        "difficulty": "Medium",
        "topics": [
                "Array"
        ],
        "description": "You are given an array of non-overlapping intervals where intervals[i] = [starti, endi] sorted in ascending order by starti. You are also given newInterval = [start, end]. Insert newInterval into intervals such that intervals is still sorted in ascending order by starti and intervals still does not have any overlapping intervals.",
        "examples": "intervals = [[1,3],[6,9]], newInterval = [2,5] -> [[1,5],[6,9]]",
        "constraints": "0 <= intervals.length <= 10^4.",
        "starter_languages": [
                "python",
                "java",
                "cpp",
                "typescript"
        ],
        "function_name": "insert",
        "parameters": [
                {
                        "name": "intervals",
                        "type": "int[][]"
                },
                {
                        "name": "newInterval",
                        "type": "int[]"
                }
        ],
        "return_type": "int[][]",
        "structure": "interval",
        "comparison_strategy": "exact",
        "test_cases": [
                {
                        "inputs": {
                                "intervals": [
                                        [
                                                1,
                                                3
                                        ],
                                        [
                                                6,
                                                9
                                        ]
                                ],
                                "newInterval": [
                                        2,
                                        5
                                ]
                        },
                        "expected": [
                                [
                                        1,
                                        5
                                ],
                                [
                                        6,
                                        9
                                ]
                        ]
                },
                {
                        "inputs": {
                                "intervals": [
                                        [
                                                1,
                                                2
                                        ],
                                        [
                                                3,
                                                5
                                        ],
                                        [
                                                6,
                                                7
                                        ],
                                        [
                                                8,
                                                10
                                        ],
                                        [
                                                12,
                                                16
                                        ]
                                ],
                                "newInterval": [
                                        4,
                                        8
                                ]
                        },
                        "expected": [
                                [
                                        1,
                                        2
                                ],
                                [
                                        3,
                                        10
                                ],
                                [
                                        12,
                                        16
                                ]
                        ]
                }
        ]
},
    {
        "id": "non-overlapping-intervals",
        "title": "Non-overlapping Intervals",
        "difficulty": "Medium",
        "topics": [
                "Array",
                "Dynamic Programming",
                "Greedy",
                "Sorting"
        ],
        "description": "Given an array of intervals where intervals[i] = [starti, endi], return the minimum number of intervals you need to remove to make the rest of the intervals non-overlapping.",
        "examples": "intervals = [[1,2],[2,3],[3,4],[1,3]] -> 1",
        "constraints": "1 <= intervals.length <= 10^5.",
        "starter_languages": [
                "python",
                "java",
                "cpp",
                "typescript"
        ],
        "function_name": "eraseOverlapIntervals",
        "parameters": [
                {
                        "name": "intervals",
                        "type": "int[][]"
                }
        ],
        "return_type": "int",
        "structure": "interval",
        "comparison_strategy": "exact",
        "test_cases": [
                {
                        "inputs": {
                                "intervals": [
                                        [
                                                1,
                                                2
                                        ],
                                        [
                                                2,
                                                3
                                        ],
                                        [
                                                3,
                                                4
                                        ],
                                        [
                                                1,
                                                3
                                        ]
                                ]
                        },
                        "expected": 1
                },
                {
                        "inputs": {
                                "intervals": [
                                        [
                                                1,
                                                2
                                        ],
                                        [
                                                1,
                                                2
                                        ],
                                        [
                                                1,
                                                2
                                        ]
                                ]
                        },
                        "expected": 2
                },
                {
                        "inputs": {
                                "intervals": [
                                        [
                                                1,
                                                2
                                        ],
                                        [
                                                2,
                                                3
                                        ]
                                ]
                        },
                        "expected": 0
                }
        ]
},
    {
        "id": "rotate-image",
        "title": "Rotate Image",
        "difficulty": "Medium",
        "topics": [
                "Array",
                "Math",
                "Matrix"
        ],
        "description": "You are given an n x n 2D matrix representing an image, rotate the image by 90 degrees (clockwise) in-place.",
        "examples": "matrix = [[1,2,3],[4,5,6],[7,8,9]] -> [[7,4,1],[8,5,2],[9,6,3]]",
        "constraints": "n == matrix.length == matrix[i].length; 1 <= n <= 20.",
        "starter_languages": [
                "python",
                "java",
                "cpp",
                "typescript"
        ],
        "function_name": "rotate",
        "parameters": [
                {
                        "name": "matrix",
                        "type": "int[][]",
                        "is_mutation_target": True
                }
        ],
        "return_type": "void",
        "structure": "in_place_matrix",
        "comparison_strategy": "in_place_mutation",
        "in_place_param_index": 0,
        "test_cases": [
                {
                        "inputs": {
                                "matrix": [
                                        [
                                                1,
                                                2,
                                                3
                                        ],
                                        [
                                                4,
                                                5,
                                                6
                                        ],
                                        [
                                                7,
                                                8,
                                                9
                                        ]
                                ]
                        },
                        "expected": [
                                [
                                        7,
                                        4,
                                        1
                                ],
                                [
                                        8,
                                        5,
                                        2
                                ],
                                [
                                        9,
                                        6,
                                        3
                                ]
                        ]
                },
                {
                        "inputs": {
                                "matrix": [
                                        [
                                                5,
                                                1,
                                                9,
                                                11
                                        ],
                                        [
                                                2,
                                                4,
                                                8,
                                                10
                                        ],
                                        [
                                                13,
                                                3,
                                                6,
                                                7
                                        ],
                                        [
                                                15,
                                                14,
                                                12,
                                                16
                                        ]
                                ]
                        },
                        "expected": [
                                [
                                        15,
                                        13,
                                        2,
                                        5
                                ],
                                [
                                        14,
                                        3,
                                        4,
                                        1
                                ],
                                [
                                        12,
                                        6,
                                        8,
                                        9
                                ],
                                [
                                        16,
                                        7,
                                        10,
                                        11
                                ]
                        ]
                }
        ]
},
    {
        "id": "search-a-2d-matrix",
        "title": "Search a 2D Matrix",
        "difficulty": "Medium",
        "topics": [
                "Array",
                "Binary Search",
                "Matrix"
        ],
        "description": "You are given an m x n integer matrix with the following two properties: Each row is sorted in non-decreasing order, and the first integer of each row is greater than the last integer of the previous row. Return True if target is in matrix or False otherwise.",
        "examples": "matrix = [[1,3,5,7],[10,11,16,20],[23,30,34,60]], target = 3 -> True",
        "constraints": "m == matrix.length, n == matrix[i].length; 1 <= m, n <= 100.",
        "starter_languages": [
                "python",
                "java",
                "cpp",
                "typescript"
        ],
        "function_name": "searchMatrix",
        "parameters": [
                {
                        "name": "matrix",
                        "type": "int[][]"
                },
                {
                        "name": "target",
                        "type": "int"
                }
        ],
        "return_type": "bool",
        "structure": "matrix",
        "comparison_strategy": "exact",
        "test_cases": [
                {
                        "inputs": {
                                "matrix": [
                                        [
                                                1,
                                                3,
                                                5,
                                                7
                                        ],
                                        [
                                                10,
                                                11,
                                                16,
                                                20
                                        ],
                                        [
                                                23,
                                                30,
                                                34,
                                                60
                                        ]
                                ],
                                "target": 3
                        },
                        "expected": True
                },
                {
                        "inputs": {
                                "matrix": [
                                        [
                                                1,
                                                3,
                                                5,
                                                7
                                        ],
                                        [
                                                10,
                                                11,
                                                16,
                                                20
                                        ],
                                        [
                                                23,
                                                30,
                                                34,
                                                60
                                        ]
                                ],
                                "target": 13
                        },
                        "expected": False
                }
        ]
},
    {
        "id": "house-robber",
        "title": "House Robber",
        "difficulty": "Medium",
        "topics": [
                "Array",
                "Dynamic Programming"
        ],
        "description": "You are a professional robber planning to rob houses along a street. Each house has a certain amount of money stashed. Adjacent houses have security systems connected and will automatically contact the police if two adjacent houses were broken into on the same night. Return the maximum amount of money you can rob tonight without alerting the police.",
        "examples": "nums = [1,2,3,1] -> 4",
        "constraints": "1 <= nums.length <= 100; 0 <= nums[i] <= 400.",
        "starter_languages": [
                "python",
                "java",
                "cpp",
                "typescript"
        ],
        "function_name": "rob",
        "parameters": [
                {
                        "name": "nums",
                        "type": "int[]"
                }
        ],
        "return_type": "int",
        "structure": "primitive_array",
        "comparison_strategy": "exact",
        "test_cases": [
                {
                        "inputs": {
                                "nums": [
                                        1,
                                        2,
                                        3,
                                        1
                                ]
                        },
                        "expected": 4
                },
                {
                        "inputs": {
                                "nums": [
                                        2,
                                        7,
                                        9,
                                        3,
                                        1
                                ]
                        },
                        "expected": 12
                },
                {
                        "inputs": {
                                "nums": [
                                        0
                                ]
                        },
                        "expected": 0
                }
        ]
},
    {
        "id": "longest-increasing-subsequence",
        "title": "Longest Increasing Subsequence",
        "difficulty": "Medium",
        "topics": [
                "Array",
                "Binary Search",
                "Dynamic Programming"
        ],
        "description": "Given an integer array nums, return the length of the longest strictly increasing subsequence.",
        "examples": "nums = [10,9,2,5,3,7,101,18] -> 4",
        "constraints": "1 <= nums.length <= 2500.",
        "starter_languages": [
                "python",
                "java",
                "cpp",
                "typescript"
        ],
        "function_name": "lengthOfLIS",
        "parameters": [
                {
                        "name": "nums",
                        "type": "int[]"
                }
        ],
        "return_type": "int",
        "structure": "primitive_array",
        "comparison_strategy": "exact",
        "test_cases": [
                {
                        "inputs": {
                                "nums": [
                                        10,
                                        9,
                                        2,
                                        5,
                                        3,
                                        7,
                                        101,
                                        18
                                ]
                        },
                        "expected": 4
                },
                {
                        "inputs": {
                                "nums": [
                                        0,
                                        1,
                                        0,
                                        3,
                                        2,
                                        3
                                ]
                        },
                        "expected": 4
                },
                {
                        "inputs": {
                                "nums": [
                                        7,
                                        7,
                                        7,
                                        7,
                                        7,
                                        7,
                                        7
                                ]
                        },
                        "expected": 1
                }
        ]
},
    {
        "id": "subsets",
        "title": "Subsets",
        "difficulty": "Medium",
        "topics": [
                "Array",
                "Backtracking",
                "Bit Manipulation"
        ],
        "description": "Given an integer array nums of unique elements, return all possible subsets (the power set). The solution set must not contain duplicate subsets. Return the solution in any order.",
        "examples": "nums = [1,2,3] -> [[],[1],[2],[1,2],[3],[1,3],[2,3],[1,2,3]]",
        "constraints": "1 <= nums.length <= 10; -10 <= nums[i] <= 10.",
        "starter_languages": [
                "python",
                "java",
                "cpp",
                "typescript"
        ],
        "function_name": "subsets",
        "parameters": [
                {
                        "name": "nums",
                        "type": "int[]"
                }
        ],
        "return_type": "int[][]",
        "structure": "primitive_array",
        "comparison_strategy": "unordered_matrix",
        "order_agnostic": True,
        "test_cases": [
                {
                        "inputs": {
                                "nums": [
                                        1,
                                        2,
                                        3
                                ]
                        },
                        "expected": [
                                [],
                                [
                                        1
                                ],
                                [
                                        2
                                ],
                                [
                                        1,
                                        2
                                ],
                                [
                                        3
                                ],
                                [
                                        1,
                                        3
                                ],
                                [
                                        2,
                                        3
                                ],
                                [
                                        1,
                                        2,
                                        3
                                ]
                        ]
                },
                {
                        "inputs": {
                                "nums": [
                                        0
                                ]
                        },
                        "expected": [
                                [],
                                [
                                        0
                                ]
                        ]
                }
        ]
},
    {
        "id": "permutations",
        "title": "Permutations",
        "difficulty": "Medium",
        "topics": [
                "Array",
                "Backtracking"
        ],
        "description": "Given an array nums of distinct integers, return all the possible permutations. You can return the answer in any order.",
        "examples": "nums = [1,2,3] -> [[1,2,3],[1,3,2],[2,1,3],[2,3,1],[3,1,2],[3,2,1]]",
        "constraints": "1 <= nums.length <= 6.",
        "starter_languages": [
                "python",
                "java",
                "cpp",
                "typescript"
        ],
        "function_name": "permute",
        "parameters": [
                {
                        "name": "nums",
                        "type": "int[]"
                }
        ],
        "return_type": "int[][]",
        "structure": "primitive_array",
        "comparison_strategy": "unordered_matrix",
        "order_agnostic": True,
        "test_cases": [
                {
                        "inputs": {
                                "nums": [
                                        1,
                                        2,
                                        3
                                ]
                        },
                        "expected": [
                                [
                                        1,
                                        2,
                                        3
                                ],
                                [
                                        1,
                                        3,
                                        2
                                ],
                                [
                                        2,
                                        1,
                                        3
                                ],
                                [
                                        2,
                                        3,
                                        1
                                ],
                                [
                                        3,
                                        1,
                                        2
                                ],
                                [
                                        3,
                                        2,
                                        1
                                ]
                        ]
                },
                {
                        "inputs": {
                                "nums": [
                                        0,
                                        1
                                ]
                        },
                        "expected": [
                                [
                                        0,
                                        1
                                ],
                                [
                                        1,
                                        0
                                ]
                        ]
                },
                {
                        "inputs": {
                                "nums": [
                                        1
                                ]
                        },
                        "expected": [
                                [
                                        1
                                ]
                        ]
                }
        ]
},
    {
        "id": "kth-largest-element-in-an-array",
        "title": "Kth Largest Element in an Array",
        "difficulty": "Medium",
        "topics": [
                "Array",
                "Divide and Conquer",
                "Sorting",
                "Heap (Priority Queue)",
                "Quickselect"
        ],
        "description": "Given an integer array nums and an integer k, return the kth largest element in the array. Can you solve it without sorting?",
        "examples": "nums = [3,2,1,5,6,4], k = 2 -> 5",
        "constraints": "1 <= k <= nums.length <= 10^5.",
        "starter_languages": [
                "python",
                "java",
                "cpp",
                "typescript"
        ],
        "function_name": "findKthLargest",
        "parameters": [
                {
                        "name": "nums",
                        "type": "int[]"
                },
                {
                        "name": "k",
                        "type": "int"
                }
        ],
        "return_type": "int",
        "structure": "primitive_array",
        "comparison_strategy": "exact",
        "test_cases": [
                {
                        "inputs": {
                                "nums": [
                                        3,
                                        2,
                                        1,
                                        5,
                                        6,
                                        4
                                ],
                                "k": 2
                        },
                        "expected": 5
                },
                {
                        "inputs": {
                                "nums": [
                                        3,
                                        2,
                                        3,
                                        1,
                                        2,
                                        4,
                                        5,
                                        5,
                                        6
                                ],
                                "k": 4
                        },
                        "expected": 4
                }
        ]
},
    {
        "id": "longest-common-prefix",
        "title": "Longest Common Prefix",
        "difficulty": "Easy",
        "topics": [
                "String",
                "Trie"
        ],
        "description": "Write a function to find the longest common prefix string amongst an array of strings. If there is no common prefix, return an empty string \"\".",
        "examples": "strs = [\"flower\",\"flow\",\"flight\"] -> \"fl\"",
        "constraints": "1 <= strs.length <= 200; 0 <= strs[i].length <= 200.",
        "starter_languages": [
                "python",
                "java",
                "cpp",
                "typescript"
        ],
        "function_name": "longestCommonPrefix",
        "parameters": [
                {
                        "name": "strs",
                        "type": "string[]"
                }
        ],
        "return_type": "string",
        "structure": "string",
        "comparison_strategy": "exact",
        "test_cases": [
                {
                        "inputs": {
                                "strs": [
                                        "flower",
                                        "flow",
                                        "flight"
                                ]
                        },
                        "expected": "fl"
                },
                {
                        "inputs": {
                                "strs": [
                                        "dog",
                                        "racecar",
                                        "car"
                                ]
                        },
                        "expected": ""
                }
        ]
},
    {
        "id": "number-of-provinces",
        "title": "Number of Provinces",
        "difficulty": "Medium",
        "topics": [
                "Depth-First Search",
                "Breadth-First Search",
                "Union Find",
                "Graph"
        ],
        "description": "There are n cities. A province is a group of directly or indirectly connected cities. You are given an n x n matrix isConnected where isConnected[i][j] = 1 if the ith city and the jth city are directly connected, and isConnected[i][j] = 0 otherwise. Return the total number of provinces.",
        "examples": "isConnected = [[1,1,0],[1,1,0],[0,0,1]] -> 2",
        "constraints": "1 <= n <= 200; isConnected[i][j] is 1 or 0.",
        "starter_languages": [
                "python",
                "java",
                "cpp",
                "typescript"
        ],
        "function_name": "findCircleNum",
        "parameters": [
                {
                        "name": "isConnected",
                        "type": "int[][]"
                }
        ],
        "return_type": "int",
        "structure": "matrix",
        "comparison_strategy": "exact",
        "test_cases": [
                {
                        "inputs": {
                                "isConnected": [
                                        [
                                                1,
                                                1,
                                                0
                                        ],
                                        [
                                                1,
                                                1,
                                                0
                                        ],
                                        [
                                                0,
                                                0,
                                                1
                                        ]
                                ]
                        },
                        "expected": 2
                },
                {
                        "inputs": {
                                "isConnected": [
                                        [
                                                1,
                                                0,
                                                0
                                        ],
                                        [
                                                0,
                                                1,
                                                0
                                        ],
                                        [
                                                0,
                                                0,
                                                1
                                        ]
                                ]
                        },
                        "expected": 3
                }
        ]
},
    {
        "id": "minimum-size-subarray-sum",
        "title": "Minimum Size Subarray Sum",
        "difficulty": "Medium",
        "topics": [
                "Array",
                "Binary Search",
                "Sliding Window",
                "Prefix Sum"
        ],
        "description": "Given an array of positive integers nums and a positive integer target, return the minimal length of a subarray whose sum is greater than or equal to target. If there is no such subarray, return 0 instead.",
        "examples": "target = 7, nums = [2,3,1,2,4,3] -> 2",
        "constraints": "1 <= target <= 10^9; 1 <= nums.length <= 10^5.",
        "starter_languages": [
                "python",
                "java",
                "cpp",
                "typescript"
        ],
        "function_name": "minSubArrayLen",
        "parameters": [
                {
                        "name": "target",
                        "type": "int"
                },
                {
                        "name": "nums",
                        "type": "int[]"
                }
        ],
        "return_type": "int",
        "structure": "primitive_array",
        "comparison_strategy": "exact",
        "test_cases": [
                {
                        "inputs": {
                                "target": 7,
                                "nums": [
                                        2,
                                        3,
                                        1,
                                        2,
                                        4,
                                        3
                                ]
                        },
                        "expected": 2
                },
                {
                        "inputs": {
                                "target": 4,
                                "nums": [
                                        1,
                                        4,
                                        4
                                ]
                        },
                        "expected": 1
                },
                {
                        "inputs": {
                                "target": 11,
                                "nums": [
                                        1,
                                        1,
                                        1,
                                        1,
                                        1,
                                        1,
                                        1,
                                        1
                                ]
                        },
                        "expected": 0
                }
        ]
},
]


def get_catalog() -> list[dict[str, Any]]:
    return PROBLEMS


def get_problem(problem_id: str) -> dict[str, Any] | None:
    from .runner import normalize_problem_id
    nid = normalize_problem_id(problem_id)
    for p in PROBLEMS:
        if normalize_problem_id(p["id"]) == nid:
            return p
    return None
