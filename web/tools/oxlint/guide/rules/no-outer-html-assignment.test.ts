import { RuleTester } from "oxlint/plugins-dev";

import { noOuterHtmlAssignmentRule } from "./no-outer-html-assignment.ts";

const tester = new RuleTester({ languageOptions: { parserOptions: { lang: "ts" } } });
const error = { messageId: "outerHtmlAssign" };

tester.run("guide/no-outer-html-assignment", noOuterHtmlAssignmentRule, {
  valid: [
    "const html = el.outerHTML;",
    "const html = el?.outerHTML ?? '';",
    "const tpl = document.createElement('template'); tpl.innerHTML = html; el.replaceWith(tpl.content);",
    "el.innerHTML = '<div>ok</div>';",
  ],
  invalid: [
    { name: "dot assignment", code: "slot.outerHTML = '<article></article>';", errors: [error] },
    { name: "computed assignment", code: "slot['outerHTML'] = '<article></article>';", errors: [error] },
    { name: "template key assignment", code: "slot[`outerHTML`] = '<article></article>';", errors: [error] },
    { name: "compound assignment", code: "slot.outerHTML += '<span></span>';", errors: [error] },
  ],
});
