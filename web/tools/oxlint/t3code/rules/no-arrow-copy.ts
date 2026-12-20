import { defineRule, type ESTree } from "@oxlint/plugins";

// Disallow raw arrow glyphs and ASCII prose arrows in UI strings and JSX text.
const RAW_ARROW_RE = /[\u2190\u2192\u2197\u2794\u279c\u27f6]|(?<!-)->(?!>)|(?<!<)<-(?!-)/u;

const MESSAGE =
  "No raw arrows (->, <-, or Unicode arrows) in product copy. Remove the arrow or use a Lucide icon / middot / en-dash instead.";

// Comments and RegExp literals are not product copy, so only string literals, template chunks, and JSX text are checked.
export default defineRule({
  meta: {
    type: "suggestion",
    docs: {
      description: "Disallow raw arrow glyphs and ASCII arrows in product copy.",
    },
  },
  create(context) {
    const check = (node: ESTree.Node, text: string | null | undefined) => {
      if (text && RAW_ARROW_RE.test(text)) {
        context.report({ node, message: MESSAGE });
      }
    };
    return {
      Literal(node) {
        if (typeof node.value === "string") check(node, node.value);
      },
      TemplateElement(node) {
        check(node, node.value.cooked);
      },
      JSXText(node) {
        check(node, node.value);
      },
    };
  },
});
