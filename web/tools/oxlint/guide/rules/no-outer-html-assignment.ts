import { defineRule, type ESTree } from "@oxlint/plugins";

const MESSAGE =
  "Do not assign to outerHTML. Safari throws NoModificationAllowedError when the parent is a DocumentFragment; use replaceElementWithHtml() or <template> + replaceWith() instead.";

function isOuterHtmlMember(node: ESTree.Node): boolean {
  if (node.type !== "MemberExpression") return false;
  if (!node.computed) {
    return node.property.type === "Identifier" && node.property.name === "outerHTML";
  }
  if (node.property.type === "Literal") {
    return node.property.value === "outerHTML";
  }
  if (node.property.type === "TemplateLiteral" && node.property.expressions.length === 0) {
    return node.property.quasis[0]?.value.cooked === "outerHTML";
  }
  return false;
}

export const noOuterHtmlAssignmentRule = defineRule({
  meta: {
    type: "problem",
    docs: {
      description: "Disallow assigning to Element.outerHTML, which throws in Safari inside DocumentFragments.",
    },
    messages: {
      outerHtmlAssign: MESSAGE,
    },
  },
  create(context) {
    return {
      AssignmentExpression(node) {
        if (isOuterHtmlMember(node.left)) {
          context.report({ node, messageId: "outerHtmlAssign" });
        }
      },
    };
  },
});

export default noOuterHtmlAssignmentRule;
