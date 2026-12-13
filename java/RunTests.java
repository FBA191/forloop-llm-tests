import org.junit.runner.*;
import org.junit.runner.notification.*;
import java.util.*;

/** Usage: java RunTests <TestClassName>. Prints one line per test: PASS|FAIL <method>. */
public class RunTests {
    public static void main(String[] a) throws Exception {
        Class<?> c = Class.forName(a[0]);
        Map<String, Boolean> res = new LinkedHashMap<>();
        JUnitCore core = new JUnitCore();
        core.addListener(new RunListener() {
            public void testStarted(Description d) { res.put(d.getMethodName(), true); }
            public void testFailure(Failure f) { res.put(f.getDescription().getMethodName(), false); }
            public void testAssumptionFailure(Failure f) { res.put(f.getDescription().getMethodName(), false); }
        });
        core.run(c);
        for (Map.Entry<String, Boolean> e : res.entrySet())
            System.out.println((e.getValue() ? "PASS " : "FAIL ") + e.getKey());
        System.exit(0);
    }
}
