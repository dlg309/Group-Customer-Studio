export function requestStatus(item) {
  return item.withdrawn ? "withdrawn" : item.status;
}

export function summarizeRequests(requests) {
  const counts = { all: requests.length, pending: 0, approved: 0, rejected: 0, withdrawn: 0 };
  for (const item of requests) counts[requestStatus(item)]++;
  return counts;
}

export function matchesRequest(item, activity, status, search) {
  if (status !== "all" && requestStatus(item) !== status) return false;
  const query = search.trim().toLowerCase();
  const id = /^(?:request\s+)?#?\s*(\d+)$/.exec(query);
  return id ? item.id === Number(id[1]) : activity.toLowerCase().includes(query);
}
