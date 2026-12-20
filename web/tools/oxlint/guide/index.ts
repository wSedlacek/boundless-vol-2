import { definePlugin } from "@oxlint/plugins";

import noOuterHtmlAssignment from "./rules/no-outer-html-assignment.ts";

export default definePlugin({
  meta: {
    name: "guide",
  },
  rules: {
    "no-outer-html-assignment": noOuterHtmlAssignment,
  },
});
