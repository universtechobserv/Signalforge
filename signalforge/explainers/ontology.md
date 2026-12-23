## The short answer

**No, ontology is not new.** The word is over 2,000 years old, and computer science has used it since the early 1990s. What is new is *why everyone is talking about it again*: LLMs and agents know language very well, but they know nothing about **your** systems. An ontology is how you hand them that knowledge in a form they can reason over.

For an observability architect this is good news. You have been building ontologies for years without calling them that: service maps, CMDBs, Kubernetes labels, OpenTelemetry attributes. This page connects the word to the things you already know.

## 1. What an ontology is, from the basics

An ontology is **an agreed model of what kinds of things exist in a world, and how they can relate to each other.**

It has four parts:

| Part | Plain meaning | SRE example |
|---|---|---|
| **Types** (classes) | the kinds of things that exist | Service, Pod, Node, Database, Alert, Team |
| **Properties** (attributes) | facts a thing of that type has | a Pod has `name`, `namespace`, `restarts` |
| **Relationships** | how types may connect | a Service *runs as* Pods; a Pod *is scheduled on* a Node |
| **Rules** (constraints) | what must or can't be true | every Pod is on exactly one Node; only a Team can *own* a Service |

The ontology is the **model**: the rules of the world. The real things that fit that model (the actual `payments-7f9c` pod on the actual `node-3`) are the **data**. Put the two together and you get a **knowledge graph**.

### Words that get mixed up

| Word | What it is | Example |
|---|---|---|
| **Taxonomy** | only an "is a kind of" tree | a Pod *is a* Workload *is a* Kubernetes object |
| **Schema** | the shape of the data you store | the columns of a table, the fields of a JSON event |
| **Ontology** | types + relationships + rules, with meaning | Service *calls* Service; Pod *scheduled on* Node; a Node has a Zone |
| **Knowledge graph** | the ontology filled with real things | `checkout` *calls* `payments`; `payments-7f9c` *scheduled on* `node-3` |

A taxonomy says what things **are**. An ontology also says how they **connect**, and that is what an RCA needs.

### The smallest unit: a triple

Every fact in a knowledge graph can be written as **subject, relationship, object**:

```
checkout       calls          payments
payments       runs_as        payments-7f9c
payments-7f9c  scheduled_on   node-3
node-3         in_zone        europe-west2-a
```

Four lines, and you can already walk from a slow checkout to a zone. That walk is the heart of RCA.

## 2. Is it new? A short timeline

| When | What happened |
|---|---|
| ~350 BC | Philosophy: Aristotle's categories. "Ontology" means the study of *what exists* |
| 1993 | Computer science: Tom Gruber defines an ontology as "an explicit specification of a conceptualization" |
| 1999–2004 | The Semantic Web: the W3C standards **RDF** (triples) and **OWL** (ontology language) |
| 2000s–2010s | IT operations: **CMDBs** hold configuration items and their relationships; monitoring tools build topology and service maps |
| 2012 | Google's **Knowledge Graph**: "things, not strings" in search |
| 2019 onward | **OpenTelemetry**: semantic conventions give telemetry a shared vocabulary |
| 2024 | **GraphRAG**: retrieval over a knowledge graph instead of only text chunks |
| 2024–2026 | Enterprise AI platforms put an "ontology" or "semantic layer" at the centre: the model of business objects, their links, and the **actions** an agent may take on them |

So the idea is old, and only the reason for using it is new: **agents need a map of the world they are acting in.**

## 3. Why AI needs it

An LLM read the internet. It knows what Kubernetes is in general. It does **not** know that your `checkout` calls `payments`, that `payments` runs on `node-3`, or that `node-3` is in the zone that had a disk incident an hour ago.

Without an ontology, the model **guesses** those links, and guessing is where hallucination comes from. With one, it **looks them up**.

What an ontology gives an AI system:

1. **Grounding:** real names and real links instead of guesses. "payments" is a real thing with a real owner.
2. **Navigation:** a path to follow. From an alert, go to the service, its dependencies, its pods, their nodes.
3. **Correct joins:** the metric, the log line and the trace all point at the *same* `payments` thing, so they can be combined.
4. **Safe actions:** rules say which actions fit which type. *Restart* is allowed on a Pod; it is **not** allowed on a Database. An agent checks the type before it acts.
5. **Explanations:** the agent can show its path ("checkout → payments → payments-7f9c → node-3: disk full"), which a human can check.
6. **Smaller context:** instead of pasting 2,000 metrics into the prompt, you give the model only the part of the graph around the incident. This is *context engineering*.

## 4. How observability is an ontology

Observability data only becomes useful when every signal says **which thing** it came from, and those things are linked. That linking is an ontology, even when nobody uses the word.

### The layers of your world

```
Business     journey "checkout"  --depends on-->   service payments
Application  service payments    --runs as----->   deployment -> pod
Platform     pod payments-7f9c   --scheduled on-->  node-3 -> zone
Infra        node-3              --is a-------->   VM -> cloud region
Signals      metric, log, span   --emitted by--->  any thing above
People       team payments-squad --owns-------->   service payments
```

An incident almost always crosses these layers: a business symptom at the top, a cause at the bottom. RCA means **walking down the graph**.

### Where you already have pieces of it

| You already use | Why it's ontology |
|---|---|
| **OpenTelemetry semantic conventions** | a shared vocabulary: `service.name`, `k8s.pod.name`, `k8s.node.name`, `cloud.region`, `http.response.status_code`. Everyone means the same thing by the same word |
| **OpenTelemetry resource attributes** | every metric, log and span says *which thing emitted it*. These are the links from signals to entities |
| **Trace context** (`trace_id`, parent span) | the *calls* relationship between services, recorded live |
| **Kubernetes' object model** | Deployment *owns* ReplicaSet *owns* Pod *runs on* Node; labels and selectors connect a Service to its Pods (`ownerReferences` are literally relationship records) |
| **Service maps and topology views** | a knowledge graph drawn from traces and metadata |
| **CMDB** | the classic hand-built ontology of configuration items and relationships |

### The lesson ops learned the hard way

Hand-maintained CMDBs **drift**: the real system changes and the model doesn't. A wrong map is worse than no map, because the agent will trust it.

The modern answer is to **build the graph from telemetry and the platform's own APIs** (traces show who calls whom; the Kubernetes API shows what runs where), and keep only the parts nobody can discover (ownership, business journeys, criticality) as curated data.

### Why naming discipline matters

If one team sends `service.name = "checkout"` and another sends `"checkout-svc"`, the graph splits into two things, and every join between them breaks. For an AI that walks the graph, a naming mismatch is a broken road. **Consistent semantic conventions are what make AI-driven RCA possible at all.**

## 5. How an RCA agent uses the ontology

Remember your earlier prompt: "Service checkout is handling 120 requests per second. Is that normal?" Here is the same incident with an ontology behind the agent:

1. **Alert:** checkout p99 latency is high. The alert carries `service.name = checkout`. That's the starting node.
2. **Look up neighbours:** checkout *calls* payments and inventory. Two paths to check.
3. **Fetch signals for each:** payments p99 is also high; inventory is fine. Follow payments.
4. **Go down a layer:** payments *runs as* 3 pods; one of them, `payments-7f9c`, has errors. Follow it.
5. **Go down again:** `payments-7f9c` *scheduled on* `node-3`; node-3 has disk pressure.
6. **Check what else shares the cause:** what else is on node-3? Two other pods, also degraded. The cause is the node, not the code.
7. **Choose a safe action:** the rules allow *cordon and drain* on a Node, with human approval. The agent proposes it; it doesn't do it alone.
8. **Explain:** checkout → payments → payments-7f9c → node-3: disk pressure. Every step names its evidence.

Without the ontology, the agent sees a slow checkout and a pile of unconnected metrics. With it, the agent has a **road map**, and each step is one tool call: *get_dependencies(service)*, *get_pods(service)*, *get_node(pod)*. Those tools are exactly what you would expose through **MCP**.

## 6. What it looks like in code

You can read this now and write it after Chapters 6 and 7 (dictionaries and loops). A real system uses a graph database; the idea is exactly this:

```python
# The knowledge graph: real things as (subject, relationship, object) triples
facts = [
    ("checkout", "calls", "payments"),
    ("checkout", "calls", "inventory"),
    ("payments", "runs_as", "payments-7f9c"),
    ("payments-7f9c", "scheduled_on", "node-3"),
    ("node-3", "in_zone", "europe-west2-a"),
]

# The ontology's rules: which actions are allowed on which type
allowed_actions = {"Pod": ["restart"], "Node": ["cordon"], "Database": []}

def neighbours(thing):
    return [(rel, obj) for subj, rel, obj in facts if subj == thing]

print(neighbours("checkout"))
# [('calls', 'payments'), ('calls', 'inventory')]
```

An agent repeats `neighbours()` from the alert outwards, fetching signals at each step, until it finds the thing whose own signals explain the symptom.

## 7. Where it sits on your AI journey

| Era | How ontology shows up |
|---|---|
| RAG | **GraphRAG**: retrieve connected facts, not only similar text chunks |
| Tool use | tools such as *get_dependencies(service)* are queries on the graph |
| Agents | the graph is the map the agent walks, step by step |
| MCP | one MCP server exposes the graph to any agent |
| Context engineering | put only the relevant part of the graph into the context window |
| Guardrails | type rules decide which actions are allowed on which things |

You don't need a separate course for this. It runs through the eras you're already scheduled to learn. When you reach the AI builder modules, watch for it.

## 8. Mistakes to avoid

- **Making it too big.** Start with 5–8 types (Service, Pod, Node, Database, Alert, Team) and grow when an incident shows a gap.
- **Hand-maintaining what can be discovered.** Build links from traces and platform APIs; curate only what can't be discovered.
- **Inconsistent names.** One name per thing, across metrics, logs, traces and the graph. Use OpenTelemetry semantic conventions.
- **Trusting it blindly.** A stale edge sends the agent down the wrong road. Record when each link was last seen, and let old links expire.

## 9. Say it in an interview (30 seconds)

"Telemetry is only as useful as the model of the system it's attached to. I treat that model as an ontology: the types of things we run, how they depend on each other, and which actions are safe on each. In practice, we discover most of it from traces and the Kubernetes API, use OpenTelemetry semantic conventions so every signal joins to the right entity, and expose the graph to agents as tools. That lets an RCA agent walk from a business symptom to an infrastructure cause step by step, with evidence a human can check, instead of guessing from a pile of unconnected metrics."

## Check yourself

1. What does an ontology add that a taxonomy doesn't?
2. Why would `"checkout"` vs `"checkout-svc"` break AI-driven RCA?
3. Name two places in OpenTelemetry that act as an ontology.
4. Why should an agent check a thing's type before it acts on it?
