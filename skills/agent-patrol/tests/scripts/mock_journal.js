// Isolated tests only. Real Code Mode sends use the Python journal.
module.exports = () => {
  const seen = new Set();
  return {
    async claim(items) {
      return {items: items.map(({marker}) => {
        const claimed = !seen.has(marker);
        seen.add(marker);
        return {marker, claimed};
      })};
    },
    async finish(items) { return {updated: items.length}; },
  };
};
