# Java 并发基础

## ConcurrentHashMap

JDK 8 的 ConcurrentHashMap 使用数组、链表和红黑树组织数据。常见读取通常不加锁，写入时通过 CAS 和 synchronized 控制桶级并发。扩容期间多个线程可以协助迁移数据，降低单线程扩容造成的停顿。

讨论 ConcurrentHashMap 时需要关注线程安全的复合操作。先检查再写入并不是原子操作，应优先考虑 putIfAbsent、computeIfAbsent 等原子方法。还需要说明弱一致性迭代器的行为，以及它与 Hashtable、Collections.synchronizedMap 的差异。

## 线程池

ThreadPoolExecutor 的关键参数包括核心线程数、最大线程数、存活时间、任务队列、线程工厂和拒绝策略。容量设计需要结合任务是 CPU 密集型还是 IO 密集型、平均耗时、峰值请求量和下游承载能力。

无界队列可能让最大线程数失效并积压大量任务；过大的有界队列会增加延迟和内存占用。生产环境通常需要设置有界队列、明确拒绝策略，并监控活跃线程数、队列长度、任务耗时和拒绝次数。

## Java 内存模型

Java 内存模型通过 happens-before 规则描述线程之间的可见性和有序性。volatile 写先行发生于后续对同一变量的读；解锁先行发生于后续对同一锁的加锁；线程启动和线程终止也有对应规则。

volatile 能保证可见性和一定的有序性，但不能让复合读改写操作自动具备原子性。计数器自增通常需要锁或 AtomicInteger、LongAdder 等原子工具。
