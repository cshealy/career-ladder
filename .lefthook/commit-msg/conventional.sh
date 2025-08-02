#!/bin/bash
# Optimized conventional commit validator

commit_msg_file=$1
commit_msg=$(cat "$commit_msg_file")

# Fast regex check using grep -E
if echo "$commit_msg" | grep -qE '^(feat|fix|docs|style|refactor|test|chore|perf|ci|build|revert)(\(.+\))?: .{1,72}$|^Merge .*|^Initial commit$'; then
    exit 0
fi

# Only show error if check failed
cat << EOF
❌ Commit message doesn't follow conventional format!

📝 Format: <type>(<scope>): <subject>
📋 Types: feat|fix|docs|style|refactor|test|chore|perf|ci|build|revert

💡 Examples:
  feat(workflow): add time limit to career ladder game
  fix(activities): handle LLM timeout gracefully
  test: add coverage for edge cases

Your message: $commit_msg
EOF

exit 1