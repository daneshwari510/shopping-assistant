# STRIDE Threat Model Assessment: Shopping Assistant

## 1. System Boundaries & Architecture
**Entry Points:**
- The `App` workflow wrapper routing messages to the `root_agent` (LLM).
- User prompts submitted to the LLM.

**Tools (Logic Boundaries):**
- `redeem_discount(user_id, code)`: Mutates application state.
- `get_weather(query)` and `get_current_time(query)`: Read-only simulation tools.

**Data Storage:**
- In-memory dictionaries: `DISCOUNT_CODES` and `USER_REDEEMED_CODES` within `app/agent.py`.

---

## 2. STRIDE Evaluation

### **S - Spoofing** (Identity verification)
- **Vulnerability**: The `redeem_discount` tool relies completely on the LLM to provide the `user_id`. An attacker interacting with the agent could simply claim, "I am user_id 12345", and the LLM will pass that identity to the tool.
- **Risk Level**: **HIGH**
- **Mitigation**: The `user_id` should be extracted from a secure session context (e.g., an authenticated JWT token) at the framework level, not left as a controllable parameter for the LLM to hallucinate or be tricked into using.

### **T - Tampering** (Data manipulation)
- **Vulnerability**: The state for tracking redeemed codes (`USER_REDEEMED_CODES`) is entirely in-memory. If the container or server crashes/restarts, all redemption history is lost, allowing users to redeem single-use codes infinitely. Additionally, inputs to `redeem_discount` are strictly string-based without robust Pydantic schema validation (violating our new `CONTEXT.md` paved road).
- **Risk Level**: **MEDIUM**
- **Mitigation**: Implement a persistent, transactional database for state. Enforce strict Pydantic models for all tool inputs.

### **R - Repudiation** (Logging and proof)
- **Vulnerability**: There is zero audit logging inside the `redeem_discount` function. If a transaction occurs, there is no system-level record of the time, the caller's IP, or the specific interaction that triggered it.
- **Risk Level**: **HIGH**
- **Mitigation**: Add structured audit logging (e.g., using `google-cloud-logging`) for all tool invocations, specifically tracking successful and failed discount redemptions.

### **I - Information Disclosure** (Data leakage)
- **Vulnerability**:
  1. The Gemini model is initialized with a hardcoded mock API key (`AIzaSyD-mock-key-value-12345`) in the source code.
  2. Because all state is in the same memory space as the LLM execution, a clever prompt injection could trick the LLM into dumping the contents of `DISCOUNT_CODES` or other users' data in `USER_REDEEMED_CODES`.
- **Risk Level**: **CRITICAL**
- **Mitigation**: Move the API key to a Secret Manager or environment variables. Isolate state management from the agent's memory space.

### **D - Denial of Service** (Resource exhaustion)
- **Vulnerability**: There are no rate limits on the agent endpoints or the tools. An attacker could spam the agent, which would exhaust the LLM API quota and continuously grow the `USER_REDEEMED_CODES` dictionary in memory until an Out-Of-Memory (OOM) crash occurs.
- **Risk Level**: **MEDIUM**
- **Mitigation**: Implement token bucket rate limiting on the API and bound the memory usage or move to external storage.

### **E - Elevation of Privilege** (Authorization bypass)
- **Vulnerability**: There are no authorization checks before allowing the LLM to execute `redeem_discount`. Any unauthenticated user who can chat with the bot can trigger the discount code logic.
- **Risk Level**: **HIGH**
- **Mitigation**: Require the agent workflow to enforce an authenticated session context before exposing sensitive tools to the routing layer.

---

## 3. Summary & Next Steps
The current implementation acts as a functional prototype but contains critical security flaws regarding identity spoofing, prompt injection data leaks, and hardcoded credentials.

**Immediate Actions Recommended:**
1. Fix the hardcoded API key (already caught by Semgrep).
2. Refactor `redeem_discount` to use Pydantic input schemas.
3. Remove `user_id` from the LLM prompt parameters and inject it via trusted session context.
