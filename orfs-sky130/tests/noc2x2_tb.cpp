// Test of the 2x2 network: every router writes to every router, then random traffic from all four at once.
// Built by scripts/sim_noc.sh. Exit code 0 only if every message arrived whole, once, in order, at the right place.
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <map>
#include <random>
#include <vector>
#include "noc.cc"

using Design = cxxrtl_design::p_noc2x2;
static std::mt19937 rng(1);
static int below(int n) { return int(rng() % unsigned(n)); }

struct Message { int src, dst, id, length; };

struct Bench {
    Design top;
    long cycle = 0, received = 0, flits = 0;
    std::deque<uint64_t> to_send[4];
    int credits[4] = {16, 16, 16, 16};               // slots of the local input of a router
    std::deque<int> held[4];                          // flits received whose slot is not given back yet
    int left[4] = {0, 0, 0, 0}, from[4], current[4], index[4];
    std::map<std::pair<int, int>, std::deque<Message>> expected;
    std::map<int, long> arrival;
    int slow = 0;                                     // 0: always ready; n: ready one cycle in n

    [[noreturn]] void fail(const char *why, int node) {
        printf("FAILED at cycle %ld, router %d: %s\n", cycle, node, why);
        exit(1);
    }
    static uint64_t payload(int src, int id, int i) {  // different for every flit, all 64 bits used
        return (uint64_t(id * 8 + i + 1) * 0x9E3779B97F4A7C15ull) ^ (uint64_t(src) << 62);
    }
    void send(int src, int dst, int id, int length) {
        uint64_t header = (uint64_t(dst & 1) << 42) | (uint64_t(dst >> 1) << 34) | (uint64_t(length) << 22)
                          | (uint64_t(id) << 2) | uint64_t(src);
        to_send[src].push_back(header);
        for (int i = 0; i < length; i++) to_send[src].push_back(payload(src, id, i));
        expected[{src, dst}].push_back({src, dst, id, length});
    }
    void receive(int node, uint64_t flit) {
        flits++;
        if (left[node] == 0) {  // header
            int src = flit & 3, id = (flit >> 2) & 0xFFFFF, length = (flit >> 22) & 0xFF;
            int dst = int((flit >> 42) & 0xFF) + 2 * int((flit >> 34) & 0xFF);
            if (dst != node) fail("message for another router", node);
            auto &queue = expected[{src, node}];
            if (queue.empty() || queue.front().id != id || queue.front().length != length)
                fail("message unexpected, or out of order", node);
            queue.pop_front();
            left[node] = length; from[node] = src; current[node] = id; index[node] = 0;
        } else {
            if (flit != payload(from[node], current[node], index[node]++)) fail("payload changed on the way", node);
            left[node]--;
        }
        if (left[node] == 0) { received++; arrival[current[node]] = cycle; }
    }
    void tick(bool reset = false) {
        uint32_t valid = 0, yummy = 0;
        cxxrtl::value<256> data;
        for (int n = 0; n < 4; n++) {
            if (!reset && !to_send[n].empty() && credits[n] > 0 && (!slow || below(2))) {
                uint64_t flit = to_send[n].front();
                to_send[n].pop_front();
                credits[n]--;
                valid |= 1u << n;
                data.data[2 * n] = uint32_t(flit);
                data.data[2 * n + 1] = uint32_t(flit >> 32);
            }
            if (!held[n].empty() && (!slow || below(slow) == 0)) { held[n].pop_front(); yummy |= 1u << n; }
        }
        top.p_reset__in.set<uint32_t>(reset);
        top.p_local__in__data.next = data;
        top.p_local__in__valid.set<uint32_t>(valid);
        top.p_local__out__yummy.set<uint32_t>(yummy);
        top.p_clk.set<bool>(false);
        top.step();
        if (!reset) {
            uint32_t out = top.p_local__out__valid.get<uint32_t>(), back = top.p_local__in__yummy.get<uint32_t>();
            for (int n = 0; n < 4; n++) {
                if (back >> n & 1 && ++credits[n] > 16) fail("more slots given back than taken", n);
                if (out >> n & 1) {
                    held[n].push_back(1);
                    if (held[n].size() > 4) fail("sent without a free slot", n);
                    receive(n, uint64_t(top.p_local__out__data.curr.data[2 * n + 1]) << 32 | top.p_local__out__data.curr.data[2 * n]);
                }
            }
        }
        top.p_clk.set<bool>(true);
        top.step();
        cycle++;
    }
    void drain(long wanted, long limit) {
        for (long end = cycle + limit; received < wanted;) {
            if (cycle > end) fail("messages lost or blocked", -1);
            tick();
        }
    }
};

int main() {
    setvbuf(stdout, nullptr, _IOLBF, 0);  // keep what was printed if the run is stopped
    Bench b;
    for (int i = 0; i < 20; i++) b.tick(true);
    for (int i = 0; i < 20; i++) b.tick();
    long sent = 0;
    int id = 0;
    printf("Alone in the network, cycles from the first flit in to the only flit out (row: from, column: to)\n");
    for (int src = 0; src < 4; src++) {
        for (int dst = 0; dst < 4; dst++) {
            long start = b.cycle;
            b.send(src, dst, ++id, 0);
            b.drain(++sent, 200);
            printf("%4ld", b.arrival[id] - start);
            for (int i = 0; i < 10; i++) b.tick();
        }
        printf("\n");
    }
    for (int slow : {0, 2, 5}) {
        b.slow = slow;
        long first = b.cycle, flits = b.flits;
        for (int i = 0; i < 2000; i++, sent++) b.send(below(4), below(4), ++id, below(8));
        b.drain(sent, 100000);
        printf("Random traffic, receivers %s: 2000 messages, %.2f flits per cycle\n",
               slow == 0 ? "always ready" : slow == 2 ? "ready 1 cycle in 2" : "ready 1 cycle in 5",
               double(b.flits - flits) / double(b.cycle - first));
    }
    for (int i = 0; i < 100; i++) b.tick();
    if (b.received != sent) b.fail("a message arrived twice", -1);
    printf("PASSED: %ld messages, %ld flits, %ld cycles\n", b.received, b.flits, b.cycle);
}
