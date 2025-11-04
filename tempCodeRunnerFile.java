import java.util.*;

public class min_chairs_req {

    static class O {
        int idx, a, p, v;

        O(int idx, int a, int p, int v) {
            this.idx = idx;
            this.a = a;
            this.p = p;
            this.v = v;
        }
    }

    static class E {
        int t, x;
        E(int t, int x) { this.t = t; this.x = x; }
    }

    static int solveChairs(List<int[]> in) {
        int n = in.size();
        List<O> list = new ArrayList<>();

        for (int i = 0; i < n; i++) {
            int[] x = in.get(i);
            list.add(new O(i, x[0], x[1], x[2]));
        }

        list.sort(Comparator.comparingInt(o -> o.a));

        PriorityQueue<O> pq = new PriorityQueue<>((a, b) -> {
            if (a.v != b.v) return b.v - a.v; 
            if (a.a != b.a) return a.a - b.a;  
            return a.p - b.p;                 
        });

        long t = 0;
        int i = 0;
        List<int[]> wait = new ArrayList<>();

        while (i < n || !pq.isEmpty()) {
            if (pq.isEmpty() && i < n)
                t = Math.max(t, list.get(i).a);

            while (i < n && list.get(i).a <= t) {
                pq.offer(list.get(i));
                i++;
            }

            if (!pq.isEmpty()) {
                O cur = pq.poll();
                long start = Math.max(t, cur.a);
                if (cur.a < start) wait.add(new int[]{cur.a, (int) start});
                t = start + cur.p;
            }
        }

        List<E> ev = new ArrayList<>();
        for (int[] w : wait) {
            ev.add(new E(w[0], 1));
            ev.add(new E(w[1], -1));
        }

        ev.sort((a, b) -> {
            if (a.t != b.t) return a.t - b.t;
            return b.x - a.x; // +1 first
        });

        int cur = 0, ans = 0;
        for (E e : ev) {
            cur += e.x;
            ans = Math.max(ans, cur);
        }
        return ans;
    }
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;

        int n = sc.nextInt();
        List<int[]> in = new ArrayList<>();

        for (int i = 0; i < n; i++) {
            int a = sc.nextInt(), p = sc.nextInt(), v = sc.nextInt();
            in.add(new int[]{a, p, v});
        }
        System.out.println(solveChairs(in));
    }
}