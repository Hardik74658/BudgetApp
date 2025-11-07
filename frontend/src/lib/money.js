export const formatINR = (amount) => {
  const n = Number(amount || 0);
  try {
    return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 2 }).format(n);
  } catch (e) {
    return `₹${n.toFixed(2)}`;
  }
};
