/**
 * Remove HTML comments while keeping a separator between surrounding text so
 * deleting a comment cannot join fragments into a new HTML tag.
 * @param {string} input
 * @returns {string}
 */
export function removeHtmlComments(input) {
  let output = "";
  let cursor = 0;

  while (cursor < input.length) {
    const markerIndex = input.indexOf("<!--", cursor);
    if (markerIndex === -1) {
      output += input.slice(cursor);
      break;
    }

    const commentStart = markerIndex > cursor && input[markerIndex - 1] === "\\"
      ? markerIndex - 1
      : markerIndex;
    output += input.slice(cursor, commentStart);

    const commentEnd = input.indexOf("-->", markerIndex + 4);
    output += " ";
    if (commentEnd === -1) break;

    cursor = commentEnd + 3;
  }

  return output;
}
