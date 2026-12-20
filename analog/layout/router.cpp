// SPDX-FileCopyrightText: © 2026 Thomas McDonagh
// SPDX-License-Identifier: Apache-2.0
// Negotiated-congestion maze router (PathFinder), called by router.py through ctypes.
// Nodes: l * nx * ny + y * nx + x. Every net is routed on its own; nodes wanted by several
// nets get more expensive from round to round until every node has one owner.
#include <algorithm>
#include <cstdint>
#include <queue>
#include <vector>

namespace {
struct Access { int pin, node; float cost; std::vector<int> occ; };
struct Net {
  int kind = 0;
  std::vector<Access> acc;
  int pins = 0;
  std::vector<int> claimed;                 // nodes held, each once
  std::vector<int> steps;                   // pairs (from, to)
  std::vector<int> used;                    // indices into acc
};
}  // namespace

extern "C" int route_core(
    int nx, int ny, int nl, const int32_t* owner, const uint8_t* no_via, const float* extra,
    int nnets, const int32_t* kinds, const int32_t* npins,
    int nacc, const int32_t* acc_net, const int32_t* acc_pin, const int32_t* acc_node,
    const float* acc_cost, const int32_t* occ_ptr, const int32_t* occ,
    int rounds, float wrong_way, float via_cost, float kind_cost,
    int max_out, int32_t* out, int32_t* out_n, int32_t* fail_net) {
  const int plane = nx * ny, N = plane * nl;
  std::vector<Net> nets(nnets);
  for (int i = 0; i < nnets; i++) nets[i].kind = kinds[i], nets[i].pins = npins[i];
  for (int i = 0; i < nacc; i++)
    nets[acc_net[i]].acc.push_back({acc_pin[i], acc_node[i], acc_cost[i],
                                    std::vector<int>(occ + occ_ptr[i], occ + occ_ptr[i + 1])});
  std::vector<int> count(N, 0);
  std::vector<float> hist(N, 0.f), dist(N);
  std::vector<int> prev(N), via_acc(N);
  std::vector<int> near[3] = {std::vector<int>(N, 0), std::vector<int>(N, 0), std::vector<int>(N, 0)};
  std::vector<int> stamp(N, 0), target(N, -1);
  int tick = 0;

  auto neighbours = [&](int n, auto f) {     // places where a wire couples into n
    const int p = n % plane, x = p % nx, y = p / nx, l = n / plane;
    f(n);
    if (x) f(n - 1);
    if (x + 1 < nx) f(n + 1);
    if (y) f(n - nx);
    if (y + 1 < ny) f(n + nx);
    if (l) f(n - plane);
    if (l + 1 < nl) f(n + plane);
  };
  auto claim = [&](Net& t, int sign) {
    for (int n : t.claimed) {
      count[n] += sign;
      if (t.kind) neighbours(n, [&](int m) { near[t.kind][m] += sign; });
    }
  };

  float pressure = 0.6f;
  std::vector<char> dirty(nnets, 1);
  for (int round = 0; round < rounds; round++) {
    for (int in = 0; in < nnets; in++) {
      if (!dirty[in]) continue;
      Net& t = nets[in];
      claim(t, -1);
      t.claimed.clear(), t.steps.clear(), t.used.clear();
      const int other = t.kind == 0 ? 0 : 3 - t.kind;
      auto cost = [&](int n) {
        float c = (1.f + extra[n + (t.kind == 2 ? N : 0)] + hist[n]) * (1.f + pressure * count[n]);
        return other ? c + kind_cost * std::min(near[other][n], 2) : c;
      };
      auto open = [&](int n) { return owner[n] == -1 || owner[n] == in; };
      std::vector<int> tree;
      std::vector<char> done(t.pins, 0);
      done[0] = 1;
      for (int left = t.pins - 1; left > 0; left--) {
        std::fill(dist.begin(), dist.end(), 1e30f);
        using Q = std::pair<float, int>;
        std::priority_queue<Q, std::vector<Q>, std::greater<Q>> q;
        for (int n : tree) dist[n] = 0, prev[n] = -1, via_acc[n] = -1, q.push({0.f, n});
        std::vector<std::vector<int>> goal_at;   // access indices by node, sparse via target
        std::vector<int> touched;
        for (int a = 0; a < (int)t.acc.size(); a++) {
          const Access& A = t.acc[a];
          float c = A.cost;
          for (int n : A.occ) c += cost(n);
          if (done[A.pin]) {
            if (c < dist[A.node]) dist[A.node] = c, prev[A.node] = -1, via_acc[A.node] = a, q.push({c, A.node});
          } else {
            if (target[A.node] < 0) target[A.node] = goal_at.size(), goal_at.emplace_back(), touched.push_back(A.node);
            goal_at[target[A.node]].push_back(a);
          }
        }
        float best = 1e30f;
        int best_node = -1, best_acc = -1;
        while (!q.empty()) {
          auto [d, n] = q.top();
          q.pop();
          if (d > dist[n]) continue;
          if (d >= best) break;
          if (target[n] >= 0)
            for (int a : goal_at[target[n]]) {
              float c = d + t.acc[a].cost;
              for (int m : t.acc[a].occ) c += m == n ? 0.f : cost(m);
              if (c < best) best = c, best_node = n, best_acc = a;
            }
          const int p = n % plane, x = p % nx, y = p / nx, l = n / plane;
          auto go = [&](int m, float step) {
            if (!open(m)) return;
            const float e = d + step * cost(m);
            if (e < dist[m]) dist[m] = e, prev[m] = n, via_acc[m] = -1, q.push({e, m});
          };
          // even layers (Metal2, Metal4) run along x, Metal3 along y
          const float sx = l % 2 == 0 ? 1.f : wrong_way, sy = l % 2 == 0 ? wrong_way : 1.f;
          if (x) go(n - 1, sx);
          if (x + 1 < nx) go(n + 1, sx);
          if (y) go(n - nx, sy);
          if (y + 1 < ny) go(n + nx, sy);
          if (l && !no_via[n - plane]) go(n - plane, via_cost);
          if (l + 1 < nl && !no_via[n]) go(n + plane, via_cost);
        }
        for (int n : touched) target[n] = -1;
        if (best_node < 0) { *fail_net = in; return 1; }
        t.used.push_back(best_acc);
        done[t.acc[best_acc].pin] = 1;
        int n = best_node;
        for (;;) {
          tree.push_back(n);
          if (prev[n] < 0) break;
          t.steps.push_back(prev[n]), t.steps.push_back(n);
          n = prev[n];
        }
        if (via_acc[n] >= 0) t.used.push_back(via_acc[n]);
      }
      std::sort(t.used.begin(), t.used.end());
      t.used.erase(std::unique(t.used.begin(), t.used.end()), t.used.end());
      tick++;
      auto add = [&](int n) { if (stamp[n] != tick) stamp[n] = tick, t.claimed.push_back(n); };
      for (int n : tree) add(n);
      for (int a : t.used) for (int n : t.acc[a].occ) add(n);
      claim(t, +1);
    }
    bool clean = true;
    for (int in = 0; in < nnets; in++) {
      dirty[in] = 0;
      for (int n : nets[in].claimed) if (count[n] > 1) dirty[in] = 1;
      if (dirty[in]) clean = false;
    }
    if (clean) {
      int k = 0;
      for (int in = 0; in < nnets; in++) {
        const Net& t = nets[in];
        for (size_t i = 0; i < t.steps.size(); i += 2) {
          if (3 * k + 3 > max_out) return 3;
          out[3 * k] = in, out[3 * k + 1] = t.steps[i], out[3 * k + 2] = t.steps[i + 1], k++;
        }
      }
      // accesses in use follow as (net, -1, index within the caller's list)
      std::vector<int> base(nnets, 0), seen(nnets, 0);
      for (int i = 0; i < nacc; i++) {
        const int in = acc_net[i], idx = seen[in]++;
        if (std::binary_search(nets[in].used.begin(), nets[in].used.end(), idx)) {
          if (3 * k + 3 > max_out) return 3;
          out[3 * k] = in, out[3 * k + 1] = -1, out[3 * k + 2] = i, k++;
        }
      }
      *out_n = k;
      *fail_net = round + 1;
      return 0;
    }
    for (int n = 0; n < N; n++) if (count[n] > 1) hist[n] += 0.8f * (count[n] - 1);
    pressure = std::min(pressure * 1.4f, 1e4f);
  }
  for (int in = 0; in < nnets; in++) if (dirty[in]) { *fail_net = in; break; }
  // report the congested nodes
  int k = 0;
  for (int n = 0; n < N && 3 * k + 3 <= max_out; n++) if (count[n] > 1) out[k++] = n;
  *out_n = k;
  return 2;
}
