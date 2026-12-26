# Codex release scan

Scanned 13 stable releases: `rust-v0.172.0` → `rust-v0.180.0`.

Source drift only; behavior and uncited callers need review. Progress was not changed.

## rust-v0.172.0 → rust-v0.173.0

Commit: `fcff6f6317b59220fa4a928b10c8f75cc706960d`

### codex-rs/core/config.schema.json — schema

```diff
--- rust-v0.172.0/codex-rs/core/config.schema.json
+++ rust-v0.173.0/codex-rs/core/config.schema.json
@@ -1003,6 +1003,9 @@
             "daemon_auto_start": {
               "type": "boolean"
             },
+            "daemon_updates": {
+              "type": "boolean"
+            },
             "daybreak_program_propagation": {
               "type": "boolean"
             },
@@ -1121,9 +1124,6 @@
               "$ref": "#/definitions/FeatureToml_for_GuardianV3ConfigToml"
             },
             "hooks": {
-              "type": "boolean"
-            },
-            "hosted_search_policy": {
               "type": "boolean"
             },
             "image_detail_original": {
@@ -2598,6 +2598,13 @@
         }
       ]
     },
+    "HookFailurePolicy": {
+      "enum": [
+        "continue",
+        "block"
+      ],
+      "type": "string"
+    },
     "HookHandlerConfig": {
       "oneOf": [
         {
@@ -2618,6 +2625,14 @@
             "commandWindows": {
               "default": null,
               "type": "string"
+            },
+            "onFailure": {
+              "allOf": [
+                {
+                  "$ref": "#/definitions/HookFailurePolicy"
+                }
+              ],
+              "description": "Failure policy for synchronous hooks that support blocking. Defaults to continue; block applies the event's blocking behavior on failure."
             },
             "statusMessage": {
               "default": null,
@@ -2648,6 +2663,14 @@
               "additionalProperties": true,
               "default": {},
               "type": "object"
+            },
+            "onFailure": {
+              "allOf": [
+                {
+                  "$ref": "#/definitions/HookFailurePolicy"
+                }
+              ],
+              "description": "Failure policy for MCP hooks that support blocking. Defaults to continue; block applies the event's blocking behavior on failure."
             },
             "server": {
               "type": "string"
@@ -5407,14 +5430,6 @@
     "ToolsToml": {
       "additionalProperties": false,
       "properties": {
-        "client_search_provider": {
-          "allOf": [
-            {
-              "$ref": "#/definitions/WebSearchProvider"
-            }
-          ],
-          "description": "Client provider preference when the model does not select a provider."
-        },
         "experimental_request_user_input": {
           "$ref": "#/definitions/ExperimentalRequestUserInput"
         },
@@ -7942,14 +7957,6 @@
       ],
       "type": "string"
     },
-    "WebSearchProvider": {
-      "description": "Provider preference selected by the resolved model catalog entry.",
-      "enum": [
-        "standalone",
-        "search_mcp"
-      ],
-      "type": "string"
-    },
     "WebSearchToolConfig": {
       "additionalProperties": false,
       "properties": {
@@ -8371,6 +8378,9 @@
         "daemon_auto_start": {
           "type": "boolean"
         },
+        "daemon_updates": {
+          "type": "boolean"
+        },
         "daybreak_program_propagation": {
           "type": "boolean"
         },
@@ -8489,9 +8499,6 @@
           "$ref": "#/definitions/FeatureToml_for_GuardianV3ConfigToml"
         },
         "hooks": {
-          "type": "boolean"
-        },
-        "hosted_search_policy": {
           "type": "boolean"
         },
         "image_detail_original": {
```

### codex-rs/core/src/exec_policy.rs — saved-runtime

```diff
--- rust-v0.172.0/codex-rs/core/src/exec_policy.rs
+++ rust-v0.173.0/codex-rs/core/src/exec_policy.rs
@@ -9,12 +9,12 @@
 use codex_config::ConfigLayerStack;
 use codex_execpolicy::AmendError;
 use codex_execpolicy::Decision;
-use codex_execpolicy::Error as ExecPolicyRuleError;
 use codex_execpolicy::Evaluation;
 use codex_execpolicy::MatchOptions;
 use codex_execpolicy::Policy;
 use codex_execpolicy::PolicyParser;
 use codex_execpolicy::RequirementsExecPolicy;
+use codex_execpolicy::RuleError as ExecPolicyRuleError;
 use codex_execpolicy::RuleMatch;
 use codex_execpolicy::blocking_append_allow_prefix_rule;
 use codex_execpolicy::blocking_append_network_rule;
```

### codex-rs/core/src/hook_runtime.rs — hook-pre-tool-stop

```diff
--- rust-v0.172.0/codex-rs/core/src/hook_runtime.rs
+++ rust-v0.173.0/codex-rs/core/src/hook_runtime.rs
@@ -246,6 +246,8 @@
             updated_input: None,
         };
     };
+
+    let reason = reason.trim_end_matches('.');
 
     if (tool_name.name() == "Bash" || tool_name.name() == "apply_patch")
         && let Some(command) = tool_input.get("command").and_then(Value::as_str)
```

### codex-rs/execpolicy/src/amend.rs — saved-writer

```diff
--- rust-v0.172.0/codex-rs/execpolicy/src/amend.rs
+++ rust-v0.173.0/codex-rs/execpolicy/src/amend.rs
@@ -6,7 +6,7 @@
 use std::path::Path;
 use std::path::PathBuf;
 
-use crate::decision::Decision;
+use crate::Decision;
 use crate::rule::NetworkRuleProtocol;
 use crate::rule::normalize_network_rule_host;
 use thiserror::Error;
```

### codex-rs/execpolicy/src/decision.rs — saved-decisions

```diff
--- rust-v0.172.0/codex-rs/execpolicy/src/decision.rs
+++ rust-v0.173.0/codex-rs/execpolicy/src/decision.rs
@@ -1,30 +0,0 @@
-use serde::Deserialize;
-use serde::Serialize;
-
-use crate::error::Error;
-use crate::error::Result;
-
-#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd, Serialize, Deserialize)]
-#[serde(rename_all = "camelCase")]
-pub enum Decision {
-    /// Command may run without further approval.
-    Allow,
-    /// Request approval from the configured reviewer; rejected with `approval_policy="never"`.
-    Prompt,
-    /// Requires a fresh human decision, independent of the configured reviewer.
-    #[serde(rename = "prompt-user")]
-    PromptUser,
-    /// Command is blocked without further consideration.
-    Forbidden,
-}
-
-impl Decision {
-    pub fn parse(raw: &str) -> Result<Self> {
-        match raw {
-            "allow" => Ok(Self::Allow),
-            "prompt" => Ok(Self::Prompt),
-            "forbidden" => Ok(Self::Forbidden),
-            other => Err(Error::InvalidDecision(other.to_string())),
-        }
-    }
-}
```

### codex-rs/execpolicy/src/parser.rs — saved-parser

```diff
--- rust-v0.172.0/codex-rs/execpolicy/src/parser.rs
+++ rust-v0.173.0/codex-rs/execpolicy/src/parser.rs
@@ -378,6 +363,7 @@
             .unwrap_or_default();
         let location = eval
             .call_stack_top_location()
+            .as_ref()
             .map(error_location_from_file_span);
 
         let mut builder = policy_builder(eval);
```

### codex-rs/execpolicy/src/policy.rs — saved-precedence

```diff
--- rust-v0.172.0/codex-rs/execpolicy/src/policy.rs
+++ rust-v0.173.0/codex-rs/execpolicy/src/policy.rs
@@ -1,595 +0,0 @@
-use crate::decision::Decision;
-use crate::error::Error;
-use crate::error::Result;
-use crate::executable_name::executable_lookup_key;
-use crate::executable_name::executable_path_lookup_key;
-use crate::rule::NetworkRule;
-use crate::rule::NetworkRuleProtocol;
-use crate::rule::PatternToken;
-use crate::rule::PrefixPattern;
-use crate::rule::PrefixRule;
-use crate::rule::RuleMatch;
-use crate::rule::RuleRef;
-use crate::rule::canonical_key;
-use crate::rule::normalize_network_rule_host;
-use codex_utils_absolute_path::AbsolutePathBuf;
-use multimap::MultiMap;
-use serde::Deserialize;
-use serde::Serialize;
-use std::collections::HashMap;
-use std::sync::Arc;
-
-type HeuristicsFallback<'a> = Option<&'a dyn Fn(&[String]) -> Decision>;
-
-#[derive(Clone, Debug, Default, Eq, PartialEq)]
-pub struct MatchOptions {
-    pub resolve_host_executables: bool,
-}
-
-#[derive(Clone, Debug)]
-pub struct Policy {
-    insensitive_rules: MultiMap<String, RuleRef>,
-    rules_by_program: MultiMap<String, RuleRef>,
-    network_rules: Vec<NetworkRule>,
-    host_executables_by_name: HashMap<String, Arc<[AbsolutePathBuf]>>,
-}
-
-/// A requirements-owned execution policy with order-independent equality.
-#[derive(Debug, Clone)]
-pub struct RequirementsExecPolicy {
-    policy: Policy,
-}
-
-impl RequirementsExecPolicy {
-    pub fn new(policy: Policy) -> Self {
-        Self { policy }
-    }
-
-    pub fn fingerprint(&self) -> Vec<String> {
-        let mut entries = Vec::new();
-        for (program, rules) in self.policy.rules().iter_all() {
-            for rule in rules {
-                entries.push(format!("{program}:{rule:?}"));
-            }
-        }
-        entries.sort();
-        entries
-    }
-}
-
-impl PartialEq for RequirementsExecPolicy {
-    fn eq(&self, other: &Self) -> bool {
-        self.fingerprint() == other.fingerprint()
-    }
-}
-
-impl Eq for RequirementsExecPolicy {}
-
-impl AsRef<Policy> for RequirementsExecPolicy {
-    fn as_ref(&self) -> &Policy {
-        &self.policy
-    }
-}
-
-impl Policy {
-    pub fn new(rules_by_program: MultiMap<String, RuleRef>) -> Self {
-        Self::from_parts(rules_by_program, Vec::new(), HashMap::new())
-    }
-
-    pub fn from_parts(
-        rules_by_program: MultiMap<String, RuleRef>,
-        network_rules: Vec<NetworkRule>,
-        host_executables_by_name: HashMap<String, Arc<[AbsolutePathBuf]>>,
-    ) -> Self {
-        let insensitive_rules = rules_by_program
-            .iter_all()
-            .flat_map(|(program, rules)| {
-                rules
-                    .iter()
-                    .filter(|rule| {
-                        rule.as_any()
-                            .downcast_ref::<PrefixRule>()
-                            .is_some_and(|rule| rule.pattern.canonical_matching)
-                    })
-                    .map(|rule| (canonical_key(program).collect::<String>(), rule.clone()))
-            })
-            .collect();
-        Self {
-            insensitive_rules,
-            rules_by_program,
-            network_rules,
-            host_executables_by_name,
-        }
-    }
-
-    pub fn empty() -> Self {
-        Self::new(MultiMap::new())
-    }
-
-    pub fn rules(&self) -> &MultiMap<String, RuleRef> {
-        &self.rules_by_program
-    }
-
-    pub fn network_rules(&self) -> &[NetworkRule] {
-        &self.network_rules
-    }
-
-    pub fn host_executables(&self) -> &HashMap<String, Arc<[AbsolutePathBuf]>> {
-        &self.host_executables_by_name
-    }
-
-    pub fn get_allowed_prefixes(&self) -> Vec<Vec<String>> {
-        let mut prefixes = Vec::new();
-
-        for (_program, rules) in self.rules_by_program.iter_all() {
-            for rule in rules {
-                let Some(prefix_rule) = rule.as_any().downcast_ref::<PrefixRule>() else {
-                    continue;
-                };
-                if prefix_rule.decision != Decision::Allow {
-                    continue;
-                }
-
-                let mut prefix = Vec::with_capacity(prefix_rule.pattern.rest.len() + 1);
-                prefix.push(prefix_rule.pattern.first.as_ref().to_string());
-                prefix.extend(prefix_rule.pattern.rest.iter().map(render_pattern_token));
-                prefixes.push(prefix);
-            }
-        }
-
-        prefixes.sort();
-        prefixes.dedup();
-        prefixes
-    }
-
-    pub fn add_prefix_rule(&mut self, prefix: &[String], decision: Decision) -> Result<()> {
-        let (first_token, rest) = prefix
-            .split_first()
-            .ok_or_else(|| Error::InvalidPattern("prefix cannot be empty".to_string()))?;
-
-        let rule: RuleRef = Arc::new(PrefixRule {
-            pattern: PrefixPattern {
-                canonical_matching: false,
-                first: Arc::from(first_token.as_str()),
-                rest: rest
-                    .iter()
-                    .map(|token| PatternToken::Single(token.clone()))
-                    .collect::<Vec<_>>()
-                    .into(),
-            },
-            decision,
-            justification: None,
-        });
-
-        self.rules_by_program.insert(first_token.clone(), rule);
-        Ok(())
-    }
-
-    pub fn add_network_rule(
-        &mut self,
-        host: &str,
-        protocol: NetworkRuleProtocol,
-        decision: Decision,
-        justification: Option<String>,
-    ) -> Result<()> {
-        let host = normalize_network_rule_host(host)?;
-        if let Some(raw) = justification.as_deref()
-            && raw.trim().is_empty()
-        {
-            return Err(Error::InvalidRule(
-                "justification cannot be empty".to_string(),
-            ));
-        }
-        self.network_rules.push(NetworkRule {
-            host,
-            protocol,
-            decision,
-            justification,
-        });
-        Ok(())
-    }
-
-    pub fn set_host_executable_paths(&mut self, name: String, paths: Vec<AbsolutePathBuf>) {
-        self.host_executables_by_name.insert(name, paths.into());
-    }
-
-    /// Check that a transported snapshot still enforces the destination's managed rules.
-    /// Exact path matches can suppress basename matching, and a later network grant can
-    /// override a managed denial for the same host.
-    pub fn preserves_managed_requirements(&self, requirements: &RequirementsExecPolicy) -> bool {
-        let managed = requirements.as_ref();
-        if self.host_executables() != managed.host_executables() {
-            return false;
-        }
-        for (program, rules) in managed.rules().iter_all() {
-            if rules
-                .iter()
-                .any(|rule| !self.contains_prefix_rule(program, rule))
-            {
-                return false;
-            }
-        }
-        for (program, rules) in self.rules().iter_all() {
-            let Ok(path) = AbsolutePathBuf::try_from(program.as_str()) else {
-                continue;
-            };
-            // A differently cased path can shadow a managed basename at that spelling.
-            if rules.iter().any(|rule| {
-                rule.as_any()
-                    .downcast_ref::<PrefixRule>()
-                    .is_some_and(|rule| rule.pattern.canonical_matching)
-            }) && let Some(name) = executable_path_lookup_key(path.as_path())
-                && managed.rules().iter_all().any(|(program, fallbacks)| {
-                    canonical_key(program).eq(canonical_key(&name))
-                        && rules
-                            .iter()
-                            .filter(|rule| {
-                                rule.as_any()
-                                    .downcast_ref::<PrefixRule>()
-                                    .is_some_and(|prefix| prefix.pattern.canonical_matching)
-                                    && !managed.contains_prefix_rule(rule.program(), rule)
-                            })
-                            .any(|rule| {
-                                fallbacks
-                                    .iter()
-                                    .any(|fallback| can_weaken_fallback(rule, fallback, rules))
-                            })
-                })
-            {
-                return false;
-            }
-            if let Some((_, fallback_rules)) = managed.host_executable_rules(&path)
-                && rules.iter().any(|rule| {
-                    !managed.contains_prefix_rule(program, rule)
-                        && fallback_rules
-                            .iter()
-                            .any(|fallback| can_weaken_fallback(rule, fallback, rules))
-                })
-            {
-                return false;
-            }
-        }
-        let (_, required_denials) = managed.compiled_network_domains();
-        let (_, snapshot_denials) = self.compiled_network_domains();
-        required_denials
-            .iter()
-            .all(|host| snapshot_denials.contains(host))
-    }
-
-    fn contains_prefix_rule(&self, program: &str, rule: &RuleRef) -> bool {
-        let Some(prefix) = rule.as_any().downcast_ref::<PrefixRule>() else {
-            return false;
-        };
-        self.rules().get_vec(program).is_some_and(|rules| {
-            rules
-                .iter()
-                .any(|candidate| candidate.as_any().downcast_ref::<PrefixRule>() == Some(prefix))
-        })
-    }
-
-    pub fn merge_overlay(&self, overlay: &Policy) -> Policy {
-        let mut combined_rules = self.rules_by_program.clone();
-        for (program, rules) in overlay.rules_by_program.iter_all() {
-            for rule in rules {
-                combined_rules.insert(program.clone(), rule.clone());
-            }
-        }
-
-        let mut combined_network_rules = self.network_rules.clone();
-        combined_network_rules.extend(overlay.network_rules.iter().cloned());
-
-        let mut host_executables_by_name = self.host_executables_by_name.clone();
-        host_executables_by_name.extend(
-            overlay
-                .host_executables_by_name
-                .iter()
-                .map(|(name, paths)| (name.clone(), paths.clone())),
-        );
-
-        Policy::from_parts(
-            combined_rules,
-            combined_network_rules,
-            host_executables_by_name,
-        )
-    }
-
-    pub fn compiled_network_domains(&self) -> (Vec<String>, Vec<String>) {
-        let mut allowed = Vec::new();
-        let mut denied = Vec::new();
-
-        for rule in &self.network_rules {
-            match rule.decision {
-                Decision::Allow => {
-                    denied.retain(|entry| entry != &rule.host);
-                    upsert_domain(&mut allowed, &rule.host);
-                }
-                Decision::Forbidden => {
-                    allowed.retain(|entry| entry != &rule.host);
-                    upsert_domain(&mut denied, &rule.host);
-                }
-                Decision::Prompt | Decision::PromptUser => {}
-            }
-        }
-
-        (allowed, denied)
-    }
-
-    pub fn check<F>(&self, cmd: &[String], heuristics_fallback: &F) -> Evaluation
-    where
-        F: Fn(&[String]) -> Decision,
-    {
-        let matched_rules = self.matches_for_command_with_options(
-            cmd,
-            Some(heuristics_fallback),
-            &MatchOptions::default(),
-        );
-        Evaluation::from_matches(matched_rules)
-    }
-
-    pub fn check_with_options<F>(
-        &self,
-        cmd: &[String],
-        heuristics_fallback: &F,
-        options: &MatchOptions,
-    ) -> Evaluation
-    where
-        F: Fn(&[String]) -> Decision,
-    {
-        let matched_rules =
-            self.matches_for_command_with_options(cmd, Some(heuristics_fallback), options);
-        Evaluation::from_matches(matched_rules)
-    }
-
-    /// Checks multiple commands and aggregates the results.
-    pub fn check_multiple<Commands, F>(
-        &self,
-        commands: Commands,
-        heuristics_fallback: &F,
-    ) -> Evaluation
-    where
-        Commands: IntoIterator,
-        Commands::Item: AsRef<[String]>,
-        F: Fn(&[String]) -> Decision,
-    {
-        self.check_multiple_with_options(commands, heuristics_fallback, &MatchOptions::default())
-    }
-
-    pub fn check_multiple_with_options<Commands, F>(
-        &self,
-        commands: Commands,
-        heuristics_fallback: &F,
-        options: &MatchOptions,
-    ) -> Evaluation
-    where
-        Commands: IntoIterator,
-        Commands::Item: AsRef<[String]>,
-        F: Fn(&[String]) -> Decision,
-    {
-        let matched_rules: Vec<RuleMatch> = commands
-            .into_iter()
-            .flat_map(|command| {
-                self.matches_for_command_with_options(
-                    command.as_ref(),
-                    Some(heuristics_fallback),
-                    options,
-                )
-            })
-            .collect();
-
-        Evaluation::from_matches(matched_rules)
-    }
-
-    /// Returns matching rules for the given command. If no rules match and
-    /// `heuristics_fallback` is provided, returns a single
-    /// `HeuristicsRuleMatch` with the decision rendered by
-    /// `heuristics_fallback`.
-    ///
-    /// If `heuristics_fallback.is_some()`, then the returned vector is
-    /// guaranteed to be non-empty.
-    pub fn matches_for_command(
-        &self,
-        cmd: &[String],
-        heuristics_fallback: HeuristicsFallback<'_>,
-    ) -> Vec<RuleMatch> {
-        self.matches_for_command_with_options(cmd, heuristics_fallback, &MatchOptions::default())
-    }
-
-    pub fn matches_for_command_with_options(
-        &self,
-        cmd: &[String],
-        heuristics_fallback: HeuristicsFallback<'_>,
-        options: &MatchOptions,
-    ) -> Vec<RuleMatch> {
-        let matched_rules = self
-            .match_exact_rules(cmd)
-            .filter(|matched_rules| !matched_rules.is_empty())
-            .or_else(|| {
-                options
-                    .resolve_host_executables
-                    .then(|| self.match_host_executable_rules(cmd))
-                    .filter(|matched_rules| !matched_rules.is_empty())
-            })
-            .unwrap_or_default();
-
-        if matched_rules.is_empty()
-            && let Some(heuristics_fallback) = heuristics_fallback
-        {
-            vec![RuleMatch::HeuristicsRuleMatch {
-                command: cmd.to_vec(),
-                decision: heuristics_fallback(cmd),
-            }]
-        } else {
-            matched_rules
-        }
-    }
-
-    fn match_exact_rules(&self, cmd: &[String]) -> Option<Vec<RuleMatch>> {
-        let first = cmd.first()?;
-        Some(
-            self.candidates(first)
-                .into_iter()
-                .filter_map(|rule| rule.matches(cmd))
-                .collect(),
-        )
-    }
-
-    fn candidates(&self, program: &str) -> Vec<&RuleRef> {
-        let mut candidates: Vec<_> = self
-            .rules_by_program
-            .get_vec(program)
-            .into_iter()
-            .flatten()
-            .collect();
-        if !self.insensitive_rules.is_empty() {
-            candidates.extend(
-                self.insensitive_rules
-                    .get_vec(&canonical_key(program).collect::<String>())
-                    .into_iter()
-                    .flatten()
-                    .filter(|rule| rule.program() != program),
-            );
-        }
-        candidates
-    }
-
-    fn match_host_executable_rules(&self, cmd: &[String]) -> Vec<RuleMatch> {
-        let Some(first) = cmd.first() else {
-            return Vec::new();
-        };
-        let Ok(program) = AbsolutePathBuf::try_from(first.clone()) else {
-            return Vec::new();
-        };
-        let Some((basename, rules)) = self.host_executable_rules(&program) else {
-            return Vec::new();
-        };
-
-        let basename_command = std::iter::once(basename)
-            .chain(cmd.iter().skip(1).cloned())
-            .collect::<Vec<_>>();
-        rules
-            .iter()
-            .filter_map(|rule| rule.matches(&basename_command))
-            .map(|rule_match| rule_match.with_resolved_program(&program))
-            .collect()
-    }
-
-    fn host_executable_rules(&self, path: &AbsolutePathBuf) -> Option<(String, Vec<&RuleRef>)> {
-        let basename = executable_path_lookup_key(path.as_path())?;
-        if let Some(paths) = self.host_executables_by_name.get(&basename)
-            && !paths.contains(path)
-        {
-            return None;
-        }
-        let mut rules = self.candidates(&basename);
-        // Canonical rules can use a different name, whose declaration also restricts the path.
-        rules.retain(|rule| {
-            rule.program() == basename.as_str()
-                || self
-                    .host_executables_by_name
-                    .get(&executable_lookup_key(rule.program()))
-                    .is_none_or(|paths| paths.contains(path))
-        });
-        Some((basename, rules))
-    }
-}
-
-fn can_weaken_fallback(exact: &RuleRef, fallback: &RuleRef, path_rules: &[RuleRef]) -> bool {
-    let (Some(exact), Some(fallback)) = (
-        exact.as_any().downcast_ref::<PrefixRule>(),
-        fallback.as_any().downcast_ref::<PrefixRule>(),
-    ) else {
-        return true;
-    };
-    if exact.decision >= fallback.decision {
-        return false;
-    }
-    let fallback_decision = fallback.decision;
-    let exact = &exact.pattern;
-    let fallback = &fallback.pattern;
-    let length = exact.rest.len().max(fallback.rest.len());
-    // Where both rules constrain an argument, use the case-sensitive spellings
-    // if available. A missing token leaves the other rule's alternatives unrestricted.
-    let overlap_at = |i: usize| {
-        let (source, filter) = if i >= exact.rest.len()
-            || (i < fallback.rest.len() && exact.canonical_matching && !fallback.canonical_matching)
-        {
-            (fallback, exact)
-        } else {
-            (exact, fallback)
-        };
-        source.rest[i].alternatives().iter().filter_map(move |arg| {
-            let matches = filter.rest.get(i).is_none_or(|token| {
-                token
-                    .alternatives()
-                    .iter()
-                    .any(|alt| filter.tokens_equal(alt, arg))
-            });
-            matches.then_some((arg, source.canonical_matching))
-        })
-    };
-    if (0..length).any(|i| overlap_at(i).next().is_none()) {
-        return false;
-    }
-    // A protecting exact rule must cover every spelling in the overlap.
-    !path_rules.iter().any(|rule| {
-        let Some(rule) = rule.as_any().downcast_ref::<PrefixRule>() else {
-            return false;
-        };
-        rule.decision >= fallback_decision
-            && (!exact.canonical_matching || rule.pattern.canonical_matching)
-            && rule.pattern.rest.len() <= length
-            && rule.pattern.rest.iter().enumerate().all(|(i, token)| {
-                overlap_at(i).all(|(arg, insensitive)| {
-                    // For a folded overlap, an exact spelling alone proves coverage
-                    // only for ASCII tokens without letters.
-                    let needs_fold = insensitive
-                        && (!arg.is_ascii() || arg.bytes().any(|b| b.is_ascii_alphabetic()));
-                    (!needs_fold || rule.pattern.canonical_matching)
-                        && token
-                            .alternatives()
-                            .iter()
-                            .any(|alt| rule.pattern.tokens_equal(alt, arg))
-                })
-            })
-    })
-}
-
-fn upsert_domain(entries: &mut Vec<String>, host: &str) {
-    entries.retain(|entry| entry != host);
-    entries.push(host.to_string());
-}
-
-fn render_pattern_token(token: &PatternToken) -> String {
-    match token {
-        PatternToken::Single(value) => value.clone(),
-        PatternToken::Alts(alternatives) => format!("[{}]", alternatives.join("|")),
-    }
-}
-
-#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
-#[serde(rename_all = "camelCase")]
-pub struct Evaluation {
-    pub decision: Decision,
-    #[serde(rename = "matchedRules")]
-    pub matched_rules: Vec<RuleMatch>,
-}
-
-impl Evaluation {
-    pub fn is_match(&self) -> bool {
-        self.matched_rules
-            .iter()
-            .any(|rule_match| !matches!(rule_match, RuleMatch::HeuristicsRuleMatch { .. }))
-    }
-
-    /// Caller is responsible for ensuring that `matched_rules` is non-empty.
-    fn from_matches(matched_rules: Vec<RuleMatch>) -> Self {
-        let decision = matched_rules.iter().map(RuleMatch::decision).max();
-        #[expect(clippy::expect_used)]
-        let decision = decision.expect("invariant failed: matched_rules must be non-empty");
-
-        Self {
-            decision,
-            matched_rules,
-        }
-    }
-}
```

### codex-rs/execpolicy/src/rule.rs — saved-match

```diff
--- rust-v0.172.0/codex-rs/execpolicy/src/rule.rs
+++ rust-v0.173.0/codex-rs/execpolicy/src/rule.rs
@@ -1,319 +0,0 @@
-use crate::decision::Decision;
-use crate::error::Error;
-use crate::error::Result;
-use crate::policy::MatchOptions;
-use crate::policy::Policy;
-use caseless::Caseless;
-use codex_utils_absolute_path::AbsolutePathBuf;
-use serde::Deserialize;
-use serde::Serialize;
-use shlex::try_join;
-use std::any::Any;
-use std::fmt::Debug;
-use std::sync::Arc;
-use unicode_normalization::UnicodeNormalization;
-
-/// Unicode canonical caseless comparison key: NFD, full case folding, then NFD.
-pub(crate) fn canonical_key(token: &str) -> impl Iterator<Item = char> + '_ {
-    token.nfd().default_case_fold().nfd()
-}
-
-/// Matches a single command token, either a fixed string or one of several allowed alternatives.
-#[derive(Clone, Debug, Eq, PartialEq)]
-pub enum PatternToken {
-    Single(String),
-    Alts(Vec<String>),
-}
-
-impl PatternToken {
-    pub fn alternatives(&self) -> &[String] {
-        match self {
-            Self::Single(expected) => std::slice::from_ref(expected),
-            Self::Alts(alternatives) => alternatives,
-        }
-    }
-}
-
-/// Prefix matcher for commands with support for alternative match tokens.
-/// First token is fixed since we key by the first token in policy.
-#[derive(Clone, Debug, Eq, PartialEq)]
-pub struct PrefixPattern {
-    pub canonical_matching: bool,
-    pub first: Arc<str>,
-    pub rest: Arc<[PatternToken]>,
-}
-
-impl PrefixPattern {
-    pub(crate) fn tokens_equal(&self, a: &str, b: &str) -> bool {
-        if self.canonical_matching {
-            canonical_key(a).eq(canonical_key(b))
-        } else {
-            a == b
-        }
-    }
-
-    pub fn matches_prefix(&self, cmd: &[String]) -> Option<Vec<String>> {
-        let pattern_length = self.rest.len() + 1;
-        if cmd.len() < pattern_length || !self.tokens_equal(&cmd[0], &self.first) {
-            return None;
-        }
-
-        for (pattern_token, cmd_token) in self.rest.iter().zip(&cmd[1..pattern_length]) {
-            if !pattern_token
-                .alternatives()
-                .iter()
-                .any(|alt| self.tokens_equal(alt, cmd_token))
-            {
-                return None;
-            }
-        }
-
-        Some(cmd[..pattern_length].to_vec())
-    }
-}
-
-#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)]
-#[serde(rename_all = "camelCase")]
-pub enum RuleMatch {
-    PrefixRuleMatch {
-        #[serde(rename = "matchedPrefix")]
-        matched_prefix: Vec<String>,
-        decision: Decision,
-        #[serde(rename = "resolvedProgram", skip_serializing_if = "Option::is_none")]
-        resolved_program: Option<AbsolutePathBuf>,
-        /// Optional rationale for why this rule exists.
-        ///
-        /// This can be supplied for any decision and may be surfaced in different contexts
-        /// (e.g., prompt reasons or rejection messages).
-        #[serde(skip_serializing_if = "Option::is_none")]
-        justification: Option<String>,
-    },
-    HeuristicsRuleMatch {
-        command: Vec<String>,
-        decision: Decision,
-    },
-}
-
-impl RuleMatch {
-    pub fn decision(&self) -> Decision {
-        match self {
-            Self::PrefixRuleMatch { decision, .. } => *decision,
-            Self::HeuristicsRuleMatch { decision, .. } => *decision,
-        }
-    }
-
-    pub fn with_resolved_program(self, resolved_program: &AbsolutePathBuf) -> Self {
-        match self {
-            Self::PrefixRuleMatch {
-                matched_prefix,
-                decision,
-                justification,
-                ..
-            } => Self::PrefixRuleMatch {
-                matched_prefix,
-                decision,
-                resolved_program: Some(resolved_program.clone()),
-                justification,
-            },
-            other => other,
-        }
-    }
-}
-
-#[derive(Clone, Debug, Eq, PartialEq)]
-pub struct PrefixRule {
-    pub pattern: PrefixPattern,
-    pub decision: Decision,
-    pub justification: Option<String>,
-}
-
-#[derive(Clone, Copy, Debug, Eq, PartialEq)]
-pub enum NetworkRuleProtocol {
-    Http,
-    Https,
-    Socks5Tcp,
-    Socks5Udp,
-}
-
-impl NetworkRuleProtocol {
-    pub fn parse(raw: &str) -> Result<Self> {
-        match raw {
-            "http" => Ok(Self::Http),
-            "https" | "https_connect" | "http-connect" => Ok(Self::Https),
-            "socks5_tcp" => Ok(Self::Socks5Tcp),
-            "socks5_udp" => Ok(Self::Socks5Udp),
-            other => Err(Error::InvalidRule(format!(
-                "network_rule protocol must be one of http, https, socks5_tcp, socks5_udp (got {other})"
-            ))),
-        }
-    }
-
-    pub fn as_policy_string(self) -> &'static str {
-        match self {
-            Self::Http => "http",
-            Self::Https => "https",
-            Self::Socks5Tcp => "socks5_tcp",
-            Self::Socks5Udp => "socks5_udp",
-        }
-    }
-}
-
-#[derive(Clone, Debug, Eq, PartialEq)]
-pub struct NetworkRule {
-    pub host: String,
-    pub protocol: NetworkRuleProtocol,
-    pub decision: Decision,
-    pub justification: Option<String>,
-}
-
-pub(crate) fn normalize_network_rule_host(raw: &str) -> Result<String> {
-    let mut host = raw.trim();
-    if host.is_empty() {
-        return Err(Error::InvalidRule(
-            "network_rule host cannot be empty".to_string(),
-        ));
-    }
-    if host.contains("://") || host.contains('/') || host.contains('?') || host.contains('#') {
-        return Err(Error::InvalidRule(
-            "network_rule host must be a hostname or IP literal (without scheme or path)"
-                .to_string(),
-        ));
-    }
-
-    if let Some(stripped) = host.strip_prefix('[') {
-        let Some((inside, rest)) = stripped.split_once(']') else {
-            return Err(Error::InvalidRule(
-                "network_rule host has an invalid bracketed IPv6 literal".to_string(),
-            ));
-        };
-        let port_ok = rest
-            .strip_prefix(':')
-            .is_some_and(|port| !port.is_empty() && port.chars().all(|c| c.is_ascii_digit()));
-        if !rest.is_empty() && !port_ok {
-            return Err(Error::InvalidRule(format!(
-                "network_rule host contains an unsupported suffix: {raw}"
-            )));
-        }
-        host = inside;
-    } else if host.matches(':').count() == 1
-        && let Some((candidate, port)) = host.rsplit_once(':')
-        && !candidate.is_empty()
-        && !port.is_empty()
-        && port.chars().all(|c| c.is_ascii_digit())
-    {
-        host = candidate;
-    }
-
-    let normalized = host.trim_end_matches('.').trim().to_ascii_lowercase();
-    if normalized.is_empty() {
-        return Err(Error::InvalidRule(
-            "network_rule host cannot be empty".to_string(),
-        ));
-    }
-    if normalized.contains('*') {
-        return Err(Error::InvalidRule(
-            "network_rule host must be a specific host; wildcards are not allowed".to_string(),
-        ));
-    }
-    if normalized.chars().any(char::is_whitespace) {
-        return Err(Error::InvalidRule(
-            "network_rule host cannot contain whitespace".to_string(),
-        ));
-    }
-
-    Ok(normalized)
-}
-
-pub trait Rule: Any + Debug + Send + Sync {
-    fn program(&self) -> &str;
-
-    fn matches(&self, cmd: &[String]) -> Option<RuleMatch>;
-
-    fn as_any(&self) -> &dyn Any;
-}
-
-pub type RuleRef = Arc<dyn Rule>;
-
-impl Rule for PrefixRule {
-    fn program(&self) -> &str {
-        self.pattern.first.as_ref()
-    }
-
-    fn matches(&self, cmd: &[String]) -> Option<RuleMatch> {
-        self.pattern
-            .matches_prefix(cmd)
-            .map(|matched_prefix| RuleMatch::PrefixRuleMatch {
-                matched_prefix,
-                decision: self.decision,
-                resolved_program: None,
-                justification: self.justification.clone(),
-            })
-    }
-
-    fn as_any(&self) -> &dyn Any {
-        self
-    }
-}
-
-/// Count how many rules match each provided example and error if any example is unmatched.
-pub(crate) fn validate_match_examples(
-    policy: &Policy,
-    rules: &[RuleRef],
-    matches: &[Vec<String>],
-) -> Result<()> {
-    let mut unmatched_examples = Vec::new();
-    let options = MatchOptions {
-        resolve_host_executables: true,
-    };
-
-    for example in matches {
-        if !policy
-            .matches_for_command_with_options(example, /*heuristics_fallback*/ None, &options)
-            .is_empty()
-        {
-            continue;
-        }
-
-        unmatched_examples.push(
-            try_join(example.iter().map(String::as_str))
-                .unwrap_or_else(|_| "unable to render example".to_string()),
-        );
-    }
-
-    if unmatched_examples.is_empty() {
-        Ok(())
-    } else {
-        Err(Error::ExampleDidNotMatch {
-            rules: rules.iter().map(|rule| format!("{rule:?}")).collect(),
-            examples: unmatched_examples,
-            location: None,
-        })
-    }
-}
-
-/// Ensure that no rule matches any provided negative example.
-pub(crate) fn validate_not_match_examples(
-    policy: &Policy,
-    _rules: &[RuleRef],
-    not_matches: &[Vec<String>],
-) -> Result<()> {
-    let options = MatchOptions {
-        resolve_host_executables: true,
-    };
-
-    for example in not_matches {
-        if let Some(rule) = policy
-            .matches_for_command_with_options(example, /*heuristics_fallback*/ None, &options)
-            .first()
-        {
-            return Err(Error::ExampleDidMatch {
-                rule: format!("{rule:?}"),
-                example: try_join(example.iter().map(String::as_str))
-                    .unwrap_or_else(|_| "unable to render example".to_string()),
-                location: None,
-            });
-        }
-    }
-
-    Ok(())
-}
```

### codex-rs/hooks/src/engine/discovery.rs — hook-block-async, hook-groups, hook-mcp-tool, hooks

```diff
--- rust-v0.172.0/codex-rs/hooks/src/engine/discovery.rs
+++ rust-v0.173.0/codex-rs/hooks/src/engine/discovery.rs
@@ -649,6 +649,28 @@
             }
         };
         for (handler_index, handler) in group.hooks.iter().cloned().enumerate() {
+            let on_failure = match &handler {
+                HookHandlerConfig::Command { on_failure, .. }
+                | HookHandlerConfig::McpTool { on_failure, .. } => *on_failure,
+                HookHandlerConfig::Prompt {} | HookHandlerConfig::Agent {} => None,
+            };
+            if on_failure == Some(codex_config::HookFailurePolicy::Block)
+                && (matches!(
+                    event_name,
+                    HookEventName::SessionEnd
+                        | HookEventName::PreModelRequest
+                        | HookEventName::PostModelRequest
+                ) || matches!(handler, HookHandlerConfig::Command { r#async: true, .. }))
+            {
+                source.record_load_failure(
+                    format!(
+                        "onFailure:block requires a synchronous hook that supports blocking in {}",
+                        source.path.display()
+                    ),
+                    warnings,
+                );
+                continue;
+            }
             let expected_app_connector_id = source.plugin_id.as_deref().and_then(|plugin_id| {
                 bundled_hook_app_connector_id(
                     plugin_id,
@@ -664,6 +686,7 @@
                     timeout_sec,
                     r#async,
                     status_message,
+                    on_failure,
                     additional_context_limit,
                 } => {
                     let command = if cfg!(windows) {
@@ -718,6 +741,7 @@
                         timeout_sec: Some(timeout_sec),
                         r#async,
                         status_message: status_message.clone(),
+                        on_failure,
                         additional_context_limit: normalized_additional_context_limit,
                     };
                     let command = source.env.iter().fold(command, |command, (key, value)| {
@@ -741,6 +765,7 @@
                     input,
                     timeout_sec,
                     status_message,
+                    on_failure,
                 } => {
                     if event_name == HookEventName::SessionEnd {
                         source.record_load_failure(
@@ -775,6 +800,7 @@
                         input: input.clone(),
                         timeout_sec: Some(timeout_sec),
                         status_message: status_message.clone(),
+                        on_failure,
                     };
                     NormalizedHandler {
                         config,
@@ -940,6 +966,7 @@
                     matcher: compiled_matcher.clone(),
                     timeout_sec,
                     status_message,
+                    on_failure: on_failure.unwrap_or_default(),
                     additional_context_limit: AdditionalContextLimit::from_config(
                         additional_context_limit,
                     ),
@@ -1199,6 +1226,7 @@
                 timeout_sec: None,
                 r#async: false,
                 status_message: None,
+                on_failure: None,
                 additional_context_limit: None,
             }],
         }
@@ -1215,6 +1243,7 @@
                 timeout_sec: None,
                 r#async: false,
                 status_message: None,
+                on_failure: None,
                 additional_context_limit: Some(additional_context_limit),
             }],
         }
@@ -1249,6 +1278,7 @@
                     input,
                     timeout_sec: Some(30),
                     status_message: Some("Scanning file".to_string()),
+                    on_failure: None,
                 }],
             }],
         );
@@ -1290,6 +1320,7 @@
                     input: serde_json::Map::new(),
                     timeout_sec: None,
                     status_message: None,
+                    on_failure: None,
                 }],
             }],
         );
@@ -1330,6 +1361,7 @@
                         input: serde_json::Map::new(),
                         timeout_sec: None,
                         status_message: None,
+                        on_failure: None,
                     },
                     HookHandlerConfig::McpTool {
                         server: "security".to_string(),
@@ -1337,6 +1369,7 @@
                         input: serde_json::Map::new(),
                         timeout_sec: Some(600),
                         status_message: None,
+                        on_failure: None,
                     },
                 ],
             }],
@@ -1393,6 +1426,52 @@
             }],
         );
         (handlers.remove(0), entries.remove(0), warnings)
+    }
+
+    #[test]
+    fn failure_policy_is_preserved_in_discovery_and_trust_hashes() {
+        for mut hook in [
+            serde_json::json!({"type": "command", "command": "echo hello"}),
+            serde_json::json!({"type": "mcp_tool", "server": "scanner", "tool": "check"}),
+        ] {
+            let source_path = source_path();
+            let hook_states = std::collections::HashMap::new();
+            let mut handlers = Vec::new();
+            let mut entries = Vec::new();
+            let mut warnings = Vec::new();
+            let mut display_order = 0;
+            for policy in [None, Some("continue"), Some("block")] {
+                if let Some(policy) = policy {
+                    hook["onFailure"] = serde_json::json!(policy);
+                }
+                append_matcher_groups(
+                    &mut handlers,
+                    &mut entries,
+                    &mut warnings,
+                    &mut display_order,
+                    &mut hook_handler_source(&source_path, &hook_states),
+                    HookEventName::PreToolUse,
+                    vec![MatcherGroup {
+                        matcher: None,
+                        hooks: vec![serde_json::from_value(hook.clone()).expect("hook")],
+                    }],
+                );
+            }
+            assert!(warnings.is_empty());
+            assert_eq!(
+                handlers
+                    .iter()
+                    .map(|handler| handler.on_failure)
+                    .collect::<Vec<_>>(),
+                vec![
+                    codex_config::HookFailurePolicy::Continue,
+                    codex_config::HookFailurePolicy::Continue,
+                    codex_config::HookFailurePolicy::Block,
+                ]
+            );
+            assert_ne!(entries[0].current_hash, entries[2].current_hash);
+            assert_ne!(entries[1].current_hash, entries[2].current_hash);
+        }
     }
 
     #[test]
@@ -1484,6 +1563,7 @@
                 matcher: None,
                 timeout_sec: 600,
                 status_message: None,
+                on_failure: Default::default(),
                 additional_context_limit: Default::default(),
                 source_path: source_path.clone().into(),
                 source: hook_source(),
@@ -1525,6 +1605,7 @@
                 matcher: Some(HookMatcher::new("^Bash$").expect("valid matcher")),
                 timeout_sec: 600,
                 status_message: None,
+                on_failure: Default::default(),
                 additional_context_limit: Default::default(),
                 source_path: source_path.clone().into(),
                 source: hook_source(),
@@ -1563,6 +1644,7 @@
                         timeout_sec: None,
                         r#async: false,
                         status_message: None,
+                        on_failure: None,
                         additional_context_limit: None,
                     },
                     HookHandlerConfig::Command {
@@ -1571,6 +1653,7 @@
                         timeout_sec: Some(600),
                         r#async: true,
                         status_message: None,
+                        on_failure: None,
                         additional_context_limit: None,
                     },
                 ],
@@ -1653,6 +1736,7 @@
                     timeout_sec: Some(600),
                     r#async: true,
                     status_message: None,
+                    on_failure: None,
                     additional_context_limit: None,
                 }],
             }],
@@ -1844,6 +1928,7 @@
                         timeout_sec: None,
                         r#async: false,
                         status_message: None,
+                        on_failure: None,
                         additional_context_limit: None,
                     }],
                 }],
@@ -1875,6 +1960,7 @@
                     timeout_sec: None,
                     r#async: false,
                     status_message: None,
+                    on_failure: None,
                     additional_context_limit: None,
                 }],
             }],
```

### codex-rs/hooks/src/engine/mod.rs — hook-failure-block

```diff
--- rust-v0.172.0/codex-rs/hooks/src/engine/mod.rs
+++ rust-v0.173.0/codex-rs/hooks/src/engine/mod.rs
@@ -208,6 +210,18 @@
     /// Only synchronous hooks can apply control effects.
     pub(crate) fn can_apply_control_effects(&self) -> bool {
         self.execution_mode() == HookExecutionMode::Sync
+    }
+
+    pub(crate) fn failure_block_reason(&self) -> Option<String> {
+        (self.on_failure == HookFailurePolicy::Block
+            && self.can_apply_control_effects()
+            && self.event_name != HookEventName::SessionEnd)
+            .then(|| {
+                format!(
+                    "{:?} hook failed. This hook is configured to block continuation on failure.",
+                    self.event_name
+                )
+            })
     }
 
     pub fn run_id(&self) -> String {
```

### codex-rs/hooks/src/events/pre_tool_use.rs — hook-pre-tool-parse

```diff
--- rust-v0.172.0/codex-rs/hooks/src/events/pre_tool_use.rs
+++ rust-v0.173.0/codex-rs/hooks/src/events/pre_tool_use.rs
@@ -299,6 +299,11 @@
         },
     }
 
+    if let Some(reason) = common::apply_failure_policy(handler, &mut status, &mut entries) {
+        should_block = true;
+        block_reason = Some(reason);
+    }
+
     let completed = HookCompletedEvent {
         turn_id,
         run: dispatcher::completed_summary(handler, &run_result, status, entries),
```

### codex-rs/otel/src/provider.rs — otel-helper-start

```diff
--- rust-v0.172.0/codex-rs/otel/src/provider.rs
+++ rust-v0.173.0/codex-rs/otel/src/provider.rs
@@ -200,10 +200,47 @@
     }
 
     pub fn try_new(settings: &OtelSettings) -> Result<Option<Self>, Box<dyn Error>> {
-        let log_enabled = !matches!(settings.exporter, OtelExporter::None);
-        let trace_enabled = !matches!(settings.trace_exporter, OtelExporter::None);
-        let metric_exporter = crate::config::resolve_exporter(&settings.metrics_exporter);
-        let metrics_enabled = !matches!(metric_exporter, OtelExporter::None);
+        Self::try_new_with_exporters::<true, false, false>(settings)
+    }
+
+    /// Builds a provider for traces over OTLP/HTTP.
+    /// Returns an error if any other signal or transport is configured.
+    pub fn try_new_http_traces(settings: &OtelSettings) -> Result<Option<Self>, Box<dyn Error>> {
+        Self::try_new_with_exporters::<false, true, false>(settings)
+    }
+
+    /// Builds a provider for metrics over OTLP/HTTP, including Statsig.
+    /// Returns an error if any other signal or transport is configured.
+    pub fn try_new_http_metrics(settings: &OtelSettings) -> Result<Option<Self>, Box<dyn Error>> {
+        Self::try_new_with_exporters::<false, false, true>(settings)
+    }
+
+    /// Selects the reachable exporter builders at compile time while sharing setup and shutdown.
+    fn try_new_with_exporters<
+        const ALL_EXPORTERS: bool,
+        const HTTP_TRACES: bool,
+        const HTTP_METRICS: bool,
+    >(
+        settings: &OtelSettings,
+    ) -> Result<Option<Self>, Box<dyn Error>> {
+        let supports_traces = ALL_EXPORTERS || HTTP_TRACES;
+        let supports_metrics = ALL_EXPORTERS || HTTP_METRICS;
+        let log_configured = !matches!(settings.exporter, OtelExporter::None);
+        let trace_configured = !matches!(settings.trace_exporter, OtelExporter::None);
+        if (!ALL_EXPORTERS && log_configured)
+            || (!supports_traces && trace_configured)
+            || (!supports_metrics && !matches!(settings.metrics_exporter, OtelExporter::None))
+        {
+            return Err("configured exporter is not supported by this provider".into());
+        }
+
+        let log_enabled = ALL_EXPORTERS && log_configured;
+        let trace_enabled = supports_traces && trace_configured;
+        let metrics_enabled = supports_metrics
+            && !matches!(
+                crate::config::resolve_exporter(&settings.metrics_exporter),
+                OtelExporter::None
+            );
 
         if !log_enabled && !trace_enabled && !metrics_enabled {
             // Tracestate propagation is process-global; clear it when these
```

### codex-rs/protocol/src/hooks.rs — hook-handlers, hook-on-failure, hook-on-failure-command, hook-on-failure-mcp

```diff
--- rust-v0.172.0/codex-rs/protocol/src/hooks.rs
+++ rust-v0.173.0/codex-rs/protocol/src/hooks.rs
@@ -159,6 +159,10 @@
         r#async: bool,
         #[serde(default, rename = "statusMessage")]
         status_message: Option<String>,
+        /// Failure policy for synchronous hooks that support blocking.
+        /// Defaults to continue; block applies the event's blocking behavior on failure.
+        #[serde(default, rename = "onFailure", skip_serializing_if = "Option::is_none")]
+        on_failure: Option<HookFailurePolicy>,
         /// Approximate token threshold for spilling this hook's `additionalContext` to disk.
         /// Unset uses 2,500 tokens; `0` disables spilling for this hook. The threshold is
         /// evaluated against the original context; a spilled preview also includes recovery
@@ -180,11 +184,23 @@
         timeout_sec: Option<u64>,
         #[serde(default, rename = "statusMessage")]
         status_message: Option<String>,
+        /// Failure policy for MCP hooks that support blocking.
+        /// Defaults to continue; block applies the event's blocking behavior on failure.
+        #[serde(default, rename = "onFailure", skip_serializing_if = "Option::is_none")]
+        on_failure: Option<HookFailurePolicy>,
     },
     #[serde(rename = "prompt")]
     Prompt {},
     #[serde(rename = "agent")]
     Agent {},
+}
+
+#[derive(Debug, Default, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, JsonSchema)]
+#[serde(rename_all = "camelCase")]
+pub enum HookFailurePolicy {
+    #[default]
+    Continue,
+    Block,
 }
 
 // Reject values such as null that cannot be represented in TOML for trust hashing.
```

### codex-rs/protocol/src/protocol.rs — approval, sandbox

```diff
--- rust-v0.172.0/codex-rs/protocol/src/protocol.rs
+++ rust-v0.173.0/codex-rs/protocol/src/protocol.rs
@@ -81,6 +81,7 @@
 use serde_json::Value;
 use serde_with::serde_as;
 use strum_macros::Display;
+use strum_macros::IntoStaticStr;
 use tokio::sync::oneshot;
 use tokio::sync::watch;
 use tracing::error;
@@ -2082,8 +2083,11 @@
 }
 
 /// Agent lifecycle status, derived from emitted events.
-#[derive(Debug, Clone, Deserialize, Serialize, PartialEq, Eq, JsonSchema, TS, Default)]
+#[derive(
+    Debug, Clone, Deserialize, Serialize, PartialEq, Eq, JsonSchema, TS, Default, IntoStaticStr,
+)]
 #[serde(rename_all = "snake_case")]
+#[strum(serialize_all = "snake_case")]
 #[ts(rename_all = "snake_case")]
 pub enum AgentStatus {
     /// Agent is waiting for initialization.
@@ -2113,8 +2117,9 @@
 }
 
 /// Codex errors that we expose to clients.
-#[derive(Clone, Debug, PartialEq, Eq, JsonSchema, TS)]
+#[derive(Clone, Debug, PartialEq, Eq, JsonSchema, TS, IntoStaticStr)]
 #[schemars(rename_all = "snake_case")]
+#[strum(serialize_all = "snake_case")]
 #[ts(rename_all = "snake_case")]
 pub enum CodexErrorInfo {
     ContextWindowExceeded,
@@ -2593,6 +2598,21 @@
     /// Thread-owned plugin selection, retained even when a plugin is unavailable.
     #[serde(default)]
     pub disabled_plugin_ids: Vec<String>,
+    /// Effective Guardian recorder policy. Absent for Fixed and old snapshots.
+    #[serde(default, skip_serializing_if = "Option::is_none")]
+    #[ts(optional)]
+    pub guardian_retention: Option<GuardianRetentionPolicy>,
+}
+
+/// Resolved limits for Guardian's retained evidence, in storage bytes.
+#[derive(Debug, Clone, Copy, Deserialize, Serialize, PartialEq, Eq, JsonSchema, TS)]
+pub struct GuardianRetentionPolicy {
+    #[serde(skip_serializing_if = "Option::is_none")]
+    #[ts(optional)]
+    pub assistant_record_bytes: Option<usize>,
+    #[serde(skip_serializing_if = "Option::is_none")]
+    #[ts(optional)]
+    pub user_record_bytes: Option<usize>,
 }
 
 #[derive(Debug, Clone, Deserialize, Serialize, Default, PartialEq, Eq, JsonSchema, TS)]
@@ -4733,8 +4753,9 @@
     pub duration_ms: Option<i64>,
 }
 
-#[derive(Debug, Clone, Deserialize, Serialize, PartialEq, JsonSchema, TS)]
+#[derive(Debug, Clone, Deserialize, Serialize, PartialEq, JsonSchema, TS, IntoStaticStr)]
 #[serde(rename_all = "snake_case")]
+#[strum(serialize_all = "snake_case")]
 pub enum TurnAbortReason {
     Interrupted,
     Replaced,
```

### Configuration fields

[Schema at this release](https://github.com/openai/codex/blob/fcff6f6317b59220fa4a928b10c8f75cc706960d/codex-rs/core/config.schema.json)

- Added: `features.daemon_updates`
- Removed: `features.hosted_search_policy`
- Changed: `hooks.Interrupt[].hooks[]`
- Added: `hooks.Interrupt[].hooks[].onFailure`
- Changed: `hooks.PermissionRequest[].hooks[]`
- Added: `hooks.PermissionRequest[].hooks[].onFailure`
- Changed: `hooks.PostCompact[].hooks[]`
- Added: `hooks.PostCompact[].hooks[].onFailure`
- Changed: `hooks.PostModelRequest[].hooks[]`
- Added: `hooks.PostModelRequest[].hooks[].onFailure`
- Changed: `hooks.PostToolUse[].hooks[]`
- Added: `hooks.PostToolUse[].hooks[].onFailure`
- Changed: `hooks.PreCompact[].hooks[]`
- Added: `hooks.PreCompact[].hooks[].onFailure`
- Changed: `hooks.PreModelRequest[].hooks[]`
- Added: `hooks.PreModelRequest[].hooks[].onFailure`
- Changed: `hooks.PreToolUse[].hooks[]`
- Added: `hooks.PreToolUse[].hooks[].onFailure`
- Changed: `hooks.SessionEnd[].hooks[]`
- Added: `hooks.SessionEnd[].hooks[].onFailure`
- Changed: `hooks.SessionStart[].hooks[]`
- Added: `hooks.SessionStart[].hooks[].onFailure`
- Changed: `hooks.Stop[].hooks[]`
- Added: `hooks.Stop[].hooks[].onFailure`
- Changed: `hooks.SubagentStart[].hooks[]`
- Added: `hooks.SubagentStart[].hooks[].onFailure`
- Changed: `hooks.SubagentStop[].hooks[]`
- Added: `hooks.SubagentStop[].hooks[].onFailure`
- Changed: `hooks.UserPromptSubmit[].hooks[]`
- Added: `hooks.UserPromptSubmit[].hooks[].onFailure`
- Added: `profiles.*.features.daemon_updates`
- Removed: `profiles.*.features.hosted_search_policy`
- Removed: `profiles.*.tools.client_search_provider`
- Removed: `tools.client_search_provider`

## rust-v0.173.0 → rust-v0.174.0

Commit: `2d42293d1d32079068f1e4ed8aa70fdbf146ec01`

### codex-rs/config/src/config_requirements.rs — network-fields

```diff
--- rust-v0.173.0/codex-rs/config/src/config_requirements.rs
+++ rust-v0.174.0/codex-rs/config/src/config_requirements.rs
@@ -612,9 +625,7 @@
     }
 }
 
-/// Legacy list normalization is intentionally lossy: explicit empty legacy
-/// lists are treated as unset when converted to the canonical network
-/// permission shape.
+/// Empty legacy domain lists contribute no keyed rules.
 fn legacy_domain_permissions_from_lists(
     allowed_domains: Option<Vec<String>>,
     denied_domains: Option<Vec<String>>,
```

### codex-rs/config/src/mcp_types.rs — mcp, mcp-headers-helper, mcp-inline-fields, mcp-transport

```diff
--- rust-v0.173.0/codex-rs/config/src/mcp_types.rs
+++ rust-v0.174.0/codex-rs/config/src/mcp_types.rs
@@ -414,7 +414,15 @@
     #[schemars(skip)]
     pub bearer_token: Option<String>,
     pub bearer_token_env_var: Option<String>,
+    /// Local shell command that prints a JSON object of HTTP headers. If the same entry
+    /// sets http_headers_helper_env_vars (even to []), use an unquoted absolute
+    /// executable path instead (ending in .exe on Windows).
     pub http_headers_helper: Option<String>,
+    /// Extra host environment variables to pass to the helper. A nonempty list requires
+    /// the URL and absolute helper path in the same user or administrator entry.
+    /// Set an empty list to clear an inherited grant. Revocation applies to new sessions
+    /// and to open threads after a successful MCP configuration reload.
+    pub http_headers_helper_env_vars: Option<Vec<String>>,
 
     // shared
     #[serde(default)]
@@ -480,6 +488,7 @@
             bearer_token,
             bearer_token_env_var,
             http_headers_helper,
+            http_headers_helper_env_vars,
             environment_id,
             auth,
             startup_timeout_sec,
@@ -562,12 +571,14 @@
                     "http_headers_helper is only supported for local MCP servers".to_string(),
                 );
             }
+            let http_headers_helper = http_headers_helper.map(McpHttpHeadersHelper::new);
             McpServerTransportConfig::StreamableHttp {
                 url,
                 bearer_token_env_var,
                 http_headers,
                 env_http_headers,
                 http_headers_helper,
+                http_headers_helper_env_vars,
             }
         } else {
             return Err("invalid transport".to_string());
@@ -653,6 +664,26 @@
     true
 }
 
+/// Launch settings for the local MCP HTTP header helper.
+#[derive(Serialize, Deserialize, Debug, Clone, PartialEq, JsonSchema)]
+#[serde(transparent)]
+pub struct McpHttpHeadersHelper {
+    pub command: String,
+    /// None selects shell syntax. Some selects direct execution with the resolved grant,
+    /// which can be empty after revocation.
+    #[serde(skip)]
+    pub env_vars: Option<Vec<McpServerEnvVar>>,
+}
+
+impl McpHttpHeadersHelper {
+    pub fn new(command: impl Into<String>) -> Self {
+        Self {
+            command: command.into(),
+            env_vars: None,
+        }
+    }
+}
+
 #[derive(Serialize, Deserialize, Debug, Clone, PartialEq, JsonSchema)]
 #[serde(untagged, deny_unknown_fields, rename_all = "snake_case")]
 pub enum McpServerTransportConfig {
@@ -682,10 +713,13 @@
         /// HTTP headers where the value is sourced from an environment variable.
         #[serde(default, skip_serializing_if = "Option::is_none")]
         env_http_headers: Option<HashMap<String, String>>,
-        /// Local-only shell command that prints a JSON object of dynamic HTTP headers.
+        /// Local-only helper that prints a JSON object of dynamic HTTP headers.
         /// The command may be visible to local process inspection; do not embed credentials.
         #[serde(default, skip_serializing_if = "Option::is_none")]
-        http_headers_helper: Option<String>,
+        http_headers_helper: Option<McpHttpHeadersHelper>,
+        /// Declared names for config reads and edits. Launches use the resolved names on the helper.
+        #[serde(default, skip_serializing_if = "Option::is_none")]
+        http_headers_helper_env_vars: Option<Vec<String>>,
     },
 }
```

### codex-rs/config/src/types.rs — apps, tui-fields

```diff
--- rust-v0.173.0/codex-rs/config/src/types.rs
+++ rust-v0.174.0/codex-rs/config/src/types.rs
@@ -7,6 +7,7 @@
 pub use crate::mcp_ema::McpEnterpriseManagedAuthConfig;
 pub use crate::mcp_ema::McpServerIdpOAuthConfig;
 pub use crate::mcp_types::AppToolApproval;
+pub use crate::mcp_types::McpHttpHeadersHelper;
 pub use crate::mcp_types::McpServerAuth;
 pub use crate::mcp_types::McpServerConfig;
 pub use crate::mcp_types::McpServerDisabledReason;
@@ -21,6 +22,7 @@
 pub use codex_protocol::config_types::ApprovalsReviewer;
 pub use codex_protocol::config_types::ModeKind;
 pub use codex_protocol::config_types::Personality;
+pub use codex_protocol::config_types::PluginsDefaultConfig;
 use codex_protocol::config_types::SERVICE_TIER_DEFAULT_REQUEST_VALUE;
 pub use codex_protocol::config_types::ServiceTier;
 use codex_protocol::config_types::ToolExposureSurface;
@@ -68,6 +70,18 @@
 
 const fn default_enabled() -> bool {
     true
+}
+
+/// Resolved per-thread settings for the standalone image generation tool.
+pub struct ImageGenerationSettings {
+    pub provider: codex_model_provider_info::ModelProviderInfo,
+    pub http_client_factory: codex_http_client::HttpClientFactory,
+    pub gif_enabled: bool,
+    pub deferred: bool,
+}
+
+impl ImageGenerationSettings {
+    pub const NAMESPACE: &str = "image_gen";
 }
 
 /// Last selected grouping in Agent Command Center.
@@ -924,6 +938,11 @@
     #[serde(default)]
     pub default_hosts: BTreeMap<String, BTreeMap<String, String>>,
 
+    /// Preferred saved Cloud environment IDs, indexed by project and local user identity.
+    /// Read from the user configuration only.
+    #[serde(default)]
+    pub default_cloud_environments: BTreeMap<String, BTreeMap<String, String>>,
+
     #[serde(default, flatten)]
     pub notification_settings: TuiNotificationSettings,
 
@@ -983,8 +1002,8 @@
     #[serde(default = "default_true")]
     pub fullscreen_transcript: bool,
 
-    /// Summarize tool calls and collapse completed turns in the full-screen transcript. Defaults to `false`.
-    #[serde(default)]
+    /// Summarize tool calls and collapse completed turns in the full-screen transcript. Defaults to `true`.
+    #[serde(default = "default_true")]
     pub collapse_turn_details: bool,
 
     /// Preferred docked sidebar width as a percentage of the terminal. Defaults to one third.
@@ -1156,14 +1175,6 @@
 pub use crate::skills_config::SkillConfig;
 pub use crate::skills_config::SkillsConfig;
 
-/// Default activation settings for installed plugins.
-#[derive(Serialize, Deserialize, Debug, Clone, PartialEq, Eq, JsonSchema)]
-#[schemars(deny_unknown_fields)]
-pub struct PluginsDefaultConfig {
-    #[serde(default = "default_enabled")]
-    pub enabled: bool,
-}
-
 /// Plugin activation and capability settings loaded from configuration layers.
 #[derive(Serialize, Deserialize, Debug, Clone, PartialEq, Eq, Default, JsonSchema)]
 #[schemars(deny_unknown_fields)]
@@ -1180,16 +1191,13 @@
 
 impl PluginsConfigToml {
     /// Whether configuration permits a source-enabled plugin to remain active.
-    /// Without `_default`, preserve legacy source and account enablement.
-    /// Otherwise, an explicit enablement setting overrides the configured default.
+    /// Only plugins without an explicit `enabled` setting inherit `_default`.
     pub fn allows_plugin(&self, plugin_id: &str) -> bool {
-        let Some(default) = &self.default else {
-            return true;
-        };
         self.plugins
             .get(plugin_id)
             .and_then(|plugin| plugin.enabled)
-            .unwrap_or(default.enabled)
+            .or(self.default.as_ref().map(|default| default.enabled))
+            .unwrap_or(true)
     }
 }
```

### codex-rs/core/config.schema.json — schema

```diff
--- rust-v0.173.0/codex-rs/core/config.schema.json
+++ rust-v0.174.0/codex-rs/core/config.schema.json
@@ -919,6 +919,9 @@
             "code_mode": {
               "$ref": "#/definitions/FeatureToml_for_CodeModeConfigToml"
             },
+            "code_mode_all_tools_schema": {
+              "type": "boolean"
+            },
             "code_mode_buffered_exec": {
               "type": "boolean"
             },
@@ -932,6 +935,9 @@
               "type": "boolean"
             },
             "code_mode_interrupt": {
+              "type": "boolean"
+            },
+            "code_mode_mcp_result_dedup": {
               "type": "boolean"
             },
             "code_mode_only": {
@@ -965,6 +971,9 @@
               "type": "boolean"
             },
             "command_sessions_world_state": {
+              "type": "boolean"
+            },
+            "compact_filesystem_context": {
               "type": "boolean"
             },
             "compaction_image_budget": {
@@ -1010,6 +1019,9 @@
               "type": "boolean"
             },
             "default_mode_request_user_input": {
+              "type": "boolean"
+            },
+            "defer_image_generation": {
               "type": "boolean"
             },
             "defer_mailbox_preemption": {
@@ -1091,6 +1103,9 @@
               "type": "boolean"
             },
             "guardian_include_additional_context": {
+              "type": "boolean"
+            },
+            "guardian_native_action_framing": {
               "type": "boolean"
             },
             "guardian_native_multi_agent_history": {
@@ -1370,7 +1385,7 @@
               "type": "boolean"
             },
             "send_message_to_user_async": {
-              "type": "boolean"
+              "$ref": "#/definitions/FeatureToml_for_SendMessageToUserAsyncConfigToml"
             },
             "shell_snapshot": {
               "type": "boolean"
@@ -1412,6 +1427,9 @@
               "type": "boolean"
             },
             "standalone_web_search": {
+              "type": "boolean"
+            },
+            "statsig_gates": {
               "type": "boolean"
             },
             "steer": {
@@ -1526,6 +1544,9 @@
               "type": "boolean"
             },
             "web_search_cached": {
+              "type": "boolean"
+            },
+            "web_search_indexed_default": {
               "type": "boolean"
             },
             "web_search_request": {
@@ -1989,6 +2010,16 @@
         },
         {
           "$ref": "#/definitions/RuntimeAgentInstancesConfigToml"
+        }
+      ]
+    },
+    "FeatureToml_for_SendMessageToUserAsyncConfigToml": {
+      "anyOf": [
+        {
+          "type": "boolean"
+        },
+        {
+          "$ref": "#/definitions/SendMessageToUserAsyncConfigToml"
         }
       ]
     },
@@ -2522,18 +2553,84 @@
           "type": "integer"
         },
         "message_board_in_memory": {
-          "description": "Keep each fresh root's Guardian board in memory until the runtime closes. Defaults to false.",
+          "description": "Defaults to true for shadow boards and false for live boards. False disables shadow reviews.",
           "type": "boolean"
         },
         "reviewer": {
           "$ref": "#/definitions/GuardianV3ReviewerConfigToml"
+        },
+        "shadow_board_limit_mib": {
+          "description": "Maximum evidence per root shadow board in MiB. Defaults to 32. Ignored in project config.",
+          "format": "uint32",
+          "minimum": 1.0,
+          "type": "integer"
+        },
+        "shadow_enabled": {
+          "description": "Run shadow reviews alongside Guardian V2 without changing approval decisions. Ignored in project config.",
+          "type": "boolean"
         }
       },
       "type": "object"
     },
+    "GuardianV3HousekeeperBatchLimit": {
+      "oneOf": [
+        {
+          "additionalProperties": false,
+          "description": "Estimated tokens in the serialized channel catalog and new evidence.",
+          "properties": {
+            "limit": {
+              "format": "uint32",
+              "minimum": 1.0,
+              "type": "integer"
+            },
+            "mode": {
+              "enum": [
+                "tokens"
+              ],
+              "type": "string"
+            }
+          },
+          "required": [
+            "limit",
+            "mode"
+          ],
+          "type": "object"
+        },
+        {
+          "additionalProperties": false,
+          "description": "Number of new evidence records, counting each tool call and result separately.",
+          "properties": {
+            "limit": {
+              "format": "uint32",
+              "minimum": 1.0,
+              "type": "integer"
+            },
+            "mode": {
+              "enum": [
+                "messages"
+              ],
+              "type": "string"
+            }
+          },
+          "required": [
+            "limit",
+            "mode"
+          ],
+          "type": "object"
+        }
+      ]
+    },
     "GuardianV3HousekeeperConfigToml": {
       "additionalProperties": false,
       "properties": {
+        "batch_limit": {
+          "allOf": [
+            {
+              "$ref": "#/definitions/GuardianV3HousekeeperBatchLimit"
+            }
+          ],
+          "description": "Size limit for one routing batch. Defaults to 100,000 estimated tokens."
+        },
         "batch_timeout_ms": {
           "description": "Time budget for routing one batch, in milliseconds. Defaults to 90,000.",
           "format": "uint32",
@@ -2659,6 +2756,13 @@
         },
         {
           "properties": {
+            "additionalContextLimit": {
+              "description": "Approximate token threshold for spilling plaintext `additionalContext` to disk. Defaults to 2,500. For MCP hooks, `0` and values above 10,000 trigger a warning and use 10,000. Command hooks can disable spilling with `0` or set a higher threshold. The MCP ceiling mirrors the current default tool-output budget and may change in the future. Encrypted hook output has a separate byte limit.",
+              "format": "uint",
+              "maximum": 10000.0,
+              "minimum": 1.0,
+              "type": "integer"
+            },
             "input": {
               "additionalProperties": true,
               "default": {},
@@ -3505,6 +3609,10 @@
         },
         "expose_spawn_agent_model_overrides": {
           "description": "Exposes `model` and `reasoning_effort` on the multi-agent v2 spawn tool and adds corresponding guidance to root and subagent usage hints.",
+          "type": "boolean"
+        },
+        "expose_spawn_agent_service_tier": {
+          "description": "Allow V1 and V2 `spawn_agent` to select a `service_tier` for one child. Defaults to false.",
           "type": "boolean"
         },
         "hide_spawn_agent_metadata": {
@@ -4585,7 +4693,15 @@
           "type": "object"
         },
         "http_headers_helper": {
+          "description": "Local shell command that prints a JSON object of HTTP headers. If the same entry sets http_headers_helper_env_vars (even to []), use an unquoted absolute executable path instead (ending in .exe on Windows).",
           "type": "string"
+        },
+        "http_headers_helper_env_vars": {
+          "description": "Extra host environment variables to pass to the helper. A nonempty list requires the URL and absolute helper path in the same user or administrator entry. Set an empty list to clear an inherited grant. Revocation applies to new sessions and to open threads after a successful MCP configuration reload.",
+          "items": {
+            "type": "string"
+          },
+          "type": "array"
         },
         "name": {
           "default": null,
@@ -4710,9 +4826,6 @@
         },
         "version": {
           "$ref": "#/definitions/RealtimeConversationVersion"
-        },
-        "voice": {
-          "$ref": "#/definitions/RealtimeVoice"
         }
       },
       "type": "object"
@@ -4721,46 +4834,6 @@
       "enum": [
         "webrtc",
         "websocket"
-      ],
-      "type": "string"
-    },
-    "RealtimeVoice": {
-      "enum": [
-        "alloy",
-        "arbor",
-        "ash",
-        "aube",
-        "ballad",
-        "breeze",
-        "bubbie",
-        "cedar",
-        "coral",
-        "cove",
-        "echo",
-        "ember",
-        "haetsal",
-        "hanul",
-        "himari",
-        "juniper",
-        "leher",
-        "maple",
-        "marin",
-        "miko",
-        "neer",
-        "porto",
-        "rindo",
-        "rio",
-        "rivage",
-        "sage",
-        "selva",
-        "shimmer",
-        "sol",
-        "sonna",
-        "spruce",
-        "tinta",
-        "vale",
-        "verse",
-        "viola"
       ],
       "type": "string"
     },
@@ -5038,6 +5111,25 @@
             "$ref": "#/definitions/AbsolutePathBuf"
           },
           "type": "array"
+        }
+      },
+      "type": "object"
+    },
+    "SendMessageToUserAsyncConfigToml": {
+      "additionalProperties": false,
+      "description": "Controls which agents can send async user messages and how they call the tool.",
+      "properties": {
+        "direct_only": {
+          "description": "Keep async user messages top-level only (default). Set to false to follow the session's tool mode.",
+          "type": "boolean"
+        },
+        "root_agent": {
+          "description": "Sets the root agent's feature flag, just like the plain boolean shorthand. The model catalog can still enable the tool for the root when this is false.",
+          "type": "boolean"
+        },
+        "subagents": {
+          "description": "Allow spawned subagents to use the tool independently of `root_agent` and the model catalog. Defaults to false.",
+          "type": "boolean"
         }
       },
       "type": "object"
@@ -5507,8 +5599,8 @@
           "type": "boolean"
         },
         "collapse_turn_details": {
-          "default": false,
-          "description": "Summarize tool calls and collapse completed turns in the full-screen transcript. Defaults to `false`.",
+          "default": true,
+          "description": "Summarize tool calls and collapse completed turns in the full-screen transcript. Defaults to `true`.",
           "type": "boolean"
         },
         "copy_on_select": {
@@ -5524,6 +5616,17 @@
           "default": false,
           "description": "Deselect read-only transcript or footer text after Copy on select confirms delivery. Editable composer selections remain visible. Defaults to `false` and has no effect when Copy on select is off.",
           "type": "boolean"
+        },
+        "default_cloud_environments": {
+          "additionalProperties": {
+            "additionalProperties": {
+              "type": "string"
+            },
+            "type": "object"
+          },
+          "default": {},
+          "description": "Preferred saved Cloud environment IDs, indexed by project and local user identity. Read from the user configuration only.",
+          "type": "object"
         },
         "default_hosts": {
           "additionalProperties": {
@@ -8294,6 +8397,9 @@
         "code_mode": {
           "$ref": "#/definitions/FeatureToml_for_CodeModeConfigToml"
         },
+        "code_mode_all_tools_schema": {
+          "type": "boolean"
+        },
         "code_mode_buffered_exec": {
           "type": "boolean"
         },
@@ -8307,6 +8413,9 @@
           "type": "boolean"
         },
         "code_mode_interrupt": {
+          "type": "boolean"
+        },
+        "code_mode_mcp_result_dedup": {
           "type": "boolean"
         },
         "code_mode_only": {
@@ -8340,6 +8449,9 @@
           "type": "boolean"
         },
         "command_sessions_world_state": {
+          "type": "boolean"
+        },
+        "compact_filesystem_context": {
           "type": "boolean"
         },
         "compaction_image_budget": {
@@ -8385,6 +8497,9 @@
           "type": "boolean"
         },
         "default_mode_request_user_input": {
+          "type": "boolean"
+        },
+        "defer_image_generation": {
           "type": "boolean"
         },
         "defer_mailbox_preemption": {
@@ -8466,6 +8581,9 @@
           "type": "boolean"
         },
         "guardian_include_additional_context": {
+          "type": "boolean"
+        },
+        "guardian_native_action_framing": {
           "type": "boolean"
         },
         "guardian_native_multi_agent_history": {
@@ -8745,7 +8863,7 @@
           "type": "boolean"
         },
         "send_message_to_user_async": {
-          "type": "boolean"
+          "$ref": "#/definitions/FeatureToml_for_SendMessageToUserAsyncConfigToml"
         },
         "shell_snapshot": {
           "type": "boolean"
@@ -8787,6 +8905,9 @@
           "type": "boolean"
         },
         "standalone_web_search": {
+          "type": "boolean"
+        },
+        "statsig_gates": {
           "type": "boolean"
         },
         "steer": {
@@ -8901,6 +9022,9 @@
           "type": "boolean"
         },
         "web_search_cached": {
+          "type": "boolean"
+        },
+        "web_search_indexed_default": {
           "type": "boolean"
         },
         "web_search_request": {
```

### codex-rs/core/src/config/config_tests.rs — web-search-full-test, web-search-restriction

```diff
--- rust-v0.173.0/codex-rs/core/src/config/config_tests.rs
+++ rust-v0.174.0/codex-rs/core/src/config/config_tests.rs
@@ -7132,6 +7196,7 @@
     let web_search_mode = Constrained::allow_any(WebSearchMode::Cached);
     let mode = resolve_web_search_mode_for_turn(
         &web_search_mode,
+        /*web_search_mode_was_explicit*/ true,
         &PermissionProfile::Disabled,
         ProviderCapabilities::default(),
     );
@@ -7220,6 +7288,7 @@
     })?;
     let mode = resolve_web_search_mode_for_turn(
         &web_search_mode,
+        /*web_search_mode_was_explicit*/ true,
         &PermissionProfile::Disabled,
         ProviderCapabilities::default(),
     );
```

### codex-rs/core/src/config/mod.rs — web-search-turn

```diff
--- rust-v0.173.0/codex-rs/core/src/config/mod.rs
+++ rust-v0.174.0/codex-rs/core/src/config/mod.rs
@@ -3381,6 +3381,7 @@
 
 pub(crate) fn resolve_web_search_mode_for_turn(
     web_search_mode: &Constrained<WebSearchMode>,
+    web_search_mode_was_explicit: bool,
     permission_profile: &PermissionProfile,
     provider_capabilities: ProviderCapabilities,
 ) -> WebSearchMode {
@@ -3396,30 +3397,28 @@
         provider_supports_mode && web_search_mode.can_set(&mode).is_ok()
     };
 
-    if matches!(permission_profile, PermissionProfile::Disabled)
-        && !matches!(preferred, WebSearchMode::Disabled | WebSearchMode::Indexed)
-    {
-        for mode in [
-            WebSearchMode::Live,
-            WebSearchMode::Cached,
-            WebSearchMode::Disabled,
-        ] {
-            if is_allowed(mode) {
-                return mode;
+    let full_access_promotes_to_live = matches!(permission_profile, PermissionProfile::Disabled)
+        && match preferred {
+            WebSearchMode::Cached | WebSearchMode::Live => true,
+            WebSearchMode::Indexed => {
+                !web_search_mode_was_explicit
+                    && web_search_mode.can_set(&WebSearchMode::Cached).is_ok()
             }
-        }
-    } else {
-        if is_allowed(preferred) {
-            return preferred;
-        }
-        for mode in [
-            WebSearchMode::Cached,
-            WebSearchMode::Live,
-            WebSearchMode::Disabled,
-        ] {
-            if is_allowed(mode) {
-                return mode;
-            }
+            WebSearchMode::Disabled => false,
+        };
+    if full_access_promotes_to_live && is_allowed(WebSearchMode::Live) {
+        return WebSearchMode::Live;
+    }
+    if is_allowed(preferred) {
+        return preferred;
+    }
+    for mode in [
+        WebSearchMode::Cached,
+        WebSearchMode::Live,
+        WebSearchMode::Disabled,
+    ] {
+        if is_allowed(mode) {
+            return mode;
         }
     }
```

### codex-rs/core/src/mcp_tool_call.rs — permission-hook-tools

```diff
--- rust-v0.173.0/codex-rs/core/src/mcp_tool_call.rs
+++ rust-v0.174.0/codex-rs/core/src/mcp_tool_call.rs
@@ -1837,7 +1791,9 @@
         retry_reason: None,
         network_approval_context: None,
     };
-    let approval = sess.request_approval(action, approval_context).await;
+    let approval = sess
+        .request_approval(action, approval_context, /*command_approval*/ None)
+        .await;
     Some(McpToolApproval {
         decision: match approval.result {
             Ok(decision) => decision,
```

### codex-rs/core/src/unified_exec/process_manager.rs — terminal-sandbox, terminal-write

```diff
--- rust-v0.173.0/codex-rs/core/src/unified_exec/process_manager.rs
+++ rust-v0.174.0/codex-rs/core/src/unified_exec/process_manager.rs
@@ -558,39 +538,57 @@
             }
         };
         let UnifiedExecAttempt {
+            mut command_approval,
             process,
-            metrics_sidecar,
+            mut metrics_sidecar,
             permissions,
         } = attempt;
         let process = Arc::new(process);
         if let Some(completion) = completion.as_ref() {
-            let _ = completion.process.set(Arc::clone(&process));
+            completion.publish_process(&process);
         }
-        let network_denial_monitor = deferred_network_approval.as_ref().map(|deferred| {
-            terminate_process_on_network_denial(
-                Arc::clone(&process),
-                Arc::downgrade(&context.session),
-                deferred.clone(),
-            )
-        });
+        let network_denial_monitor = deferred_network_approval
+            .as_ref()
+            .map(|deferred| terminate_process_on_network_denial(&process, deferred.clone()));
 
         let output_buffer = Arc::clone(&process.output_handles().output_buffer);
-        let model_context = context.step_context.model_context();
-        let mut event_ctx = ToolEventCtx::new(
-            context.session.as_ref(),
-            context.step_context.turn.as_ref(),
-            &context.step_context.settings.model_info,
-            &context.call_id,
-            /*turn_diff_tracker*/ None,
-        );
-        event_ctx.model_context = Some(&model_context);
+        // Stop a live resumable shell only until registration.
+        let resumable = completion.is_none();
+        let mut stopped = false;
+        let mut stop_if_cancelled = || {
+            if resumable
+                && !stopped
+                && context.cancellation_token.is_cancelled()
+                && !process.exit_reported()
+            {
+                stopped = true;
+                process.abandon_start();
+            }
+            stopped
+        };
+        let mut stop_on_cancel = async || {
+            context.cancellation_token.cancelled().await;
+            stop_if_cancelled()
+        };
+        let mut attribution_interrupted = false;
         let plugin_attribution = if prepared.turn_environment.environment().is_remote() {
             let file_system = prepared.turn_environment.environment().get_filesystem();
-            context
+            let lookup = context
                 .step_context
                 .turn
-                .plugin_attribution_for_executor_command(command, &cwd, file_system.as_ref())
-                .await
+                .plugin_attribution_for_executor_command(command, &cwd, file_system.as_ref());
+            // A canceled one-shot still drives execution to its terminal event.
+            tokio::select! {
+                biased;
+                _ = context.cancellation_token.cancelled(), if completion.is_some() => {
+                    attribution_interrupted = true;
+                    // Reading the optional metrics file would wait on the same filesystem.
+                    metrics_sidecar = None;
+                    None
+                }
+                attribution = lookup => attribution,
+                true = stop_on_cancel(), if resumable => None,
+            }
         } else {
             cwd.to_abs_path().ok().and_then(|cwd| {
                 context
@@ -1020,10 +1057,19 @@
                 &context.call_id,
                 &call_id,
             );
+        // A Code Mode callback can outlive its turn while approval is pending.
+        // Cancel before a write can consume the final output of an exited remote process.
+        let has_input = !request.input.is_empty();
+        if has_input
+            && (context.cancellation_token.is_cancelled()
+                || context.step_context.turn_cancellation.is_cancelled())
+        {
+            return Err(UnifiedExecError::Cancelled);
+        }
+
         let remote_exited =
             process.has_exited() && output.drain_policy == OutputDrainPolicy::WaitForOutputClosure;
-        // A write racing with remote exit still collects the final output.
-        if !request.input.is_empty() && !remote_exited {
+        if has_input && !remote_exited {
             if !tty {
                 if request.input == INTERRUPT {
                     process.interrupt().await?;
```

### codex-rs/features/src/lib.rs — apps-feature-order

```diff
--- rust-v0.173.0/codex-rs/features/src/lib.rs
+++ rust-v0.174.0/codex-rs/features/src/lib.rs
@@ -814,7 +839,7 @@
                 "personality" | "plugin_discovery_prefetch" | "plugin_hooks" => {
                     continue;
                 }
-                "skill_env_var_dependency_prompt" => {
+                "skill_env_var_dependency_prompt" | "skill_search" => {
                     continue;
                 }
                 "terminal_resize_reflow" => {
```

### codex-rs/hooks/src/engine/discovery.rs — hook-mcp-tool, hooks

```diff
--- rust-v0.173.0/codex-rs/hooks/src/engine/discovery.rs
+++ rust-v0.174.0/codex-rs/hooks/src/engine/discovery.rs
@@ -19,7 +19,9 @@
 use codex_plugin::PluginHookSource;
 use codex_plugin::bundled_hook_app_connector_id;
 use codex_plugin::is_allowlisted_bundled_cleanup_hook;
+use codex_protocol::hooks::MAX_MCP_HOOK_CONTEXT_TOKENS;
 use codex_protocol::protocol::HookEventName;
+use codex_protocol::protocol::HookHandlerType;
 use codex_utils_absolute_path::AbsolutePathBuf;
 use codex_utils_path_uri::PathConvention;
 use codex_utils_path_uri::PathUri;
@@ -715,26 +717,13 @@
                             source.path.display()
                         ));
                     }
-                    let additional_context_limit = if matches!(
+                    let additional_context_limit = normalize_additional_context_limit(
                         event_name,
-                        codex_protocol::protocol::HookEventName::PreToolUse
-                            | codex_protocol::protocol::HookEventName::PostToolUse
-                            | codex_protocol::protocol::HookEventName::SessionStart
-                            | codex_protocol::protocol::HookEventName::UserPromptSubmit
-                            | codex_protocol::protocol::HookEventName::SubagentStart
-                    ) {
-                        additional_context_limit
-                    } else {
-                        if additional_context_limit.is_some() {
-                            warnings.push(format!(
-                                "ignoring additionalContextLimit for {event_name:?} hook in {}: this event cannot emit additionalContext",
-                                source.path.display()
-                            ));
-                        }
-                        None
-                    };
-                    let normalized_additional_context_limit = additional_context_limit
-                        .filter(|limit| *limit != DEFAULT_HOOK_OUTPUT_TOKEN_LIMIT);
+                        HookHandlerType::Command,
+                        additional_context_limit,
+                        source.path.as_path(),
+                        warnings,
+                    );
                     let config = HookHandlerConfig::Command {
                         command: command.clone(),
                         command_windows: None,
@@ -742,7 +731,8 @@
                         r#async,
                         status_message: status_message.clone(),
                         on_failure,
-                        additional_context_limit: normalized_additional_context_limit,
+                        additional_context_limit: additional_context_limit
+                            .filter(|limit| *limit != DEFAULT_HOOK_OUTPUT_TOKEN_LIMIT),
                     };
                     let command = source.env.iter().fold(command, |command, (key, value)| {
                         command.replace(&format!("${{{key}}}"), value)
@@ -766,6 +756,7 @@
                     timeout_sec,
                     status_message,
                     on_failure,
+                    additional_context_limit,
                 } => {
                     if event_name == HookEventName::SessionEnd {
                         source.record_load_failure(
@@ -794,6 +785,13 @@
                         source.path.as_path(),
                         warnings,
                     );
+                    let additional_context_limit = normalize_additional_context_limit(
+                        event_name,
+                        HookHandlerType::McpTool,
+                        additional_context_limit,
+                        source.path.as_path(),
+                        warnings,
+                    );
                     let config = HookHandlerConfig::McpTool {
                         server: server.clone(),
                         tool: tool.clone(),
@@ -801,6 +799,8 @@
                         timeout_sec: Some(timeout_sec),
                         status_message: status_message.clone(),
                         on_failure,
+                        additional_context_limit: additional_context_limit
+                            .filter(|limit| *limit != DEFAULT_HOOK_OUTPUT_TOKEN_LIMIT),
                     };
                     NormalizedHandler {
                         config,
@@ -812,7 +812,7 @@
                         },
                         timeout_sec,
                         status_message,
-                        additional_context_limit: None,
+                        additional_context_limit,
                     }
                 }
                 HookHandlerConfig::Prompt {} => {
@@ -979,6 +979,40 @@
             *display_order += 1;
         }
     }
+}
+
+fn normalize_additional_context_limit(
+    event_name: HookEventName,
+    handler_type: HookHandlerType,
+    limit: Option<usize>,
+    path: &Path,
+    warnings: &mut Vec<String>,
+) -> Option<usize> {
+    let limit = limit?;
+    if !matches!(
+        event_name,
+        HookEventName::PreToolUse
+            | HookEventName::PostToolUse
+            | HookEventName::SessionStart
+            | HookEventName::UserPromptSubmit
+            | HookEventName::SubagentStart
+    ) {
+        warnings.push(format!(
+            "ignoring additionalContextLimit for {event_name:?} hook in {}: this event cannot emit additionalContext",
+            path.display()
+        ));
+        return None;
+    }
+    if handler_type == HookHandlerType::McpTool
+        && !(1..=MAX_MCP_HOOK_CONTEXT_TOKENS).contains(&limit)
+    {
+        warnings.push(format!(
+            "clamping additionalContextLimit from {limit} to {MAX_MCP_HOOK_CONTEXT_TOKENS} for MCP hook in {}",
+            path.display()
+        ));
+        return Some(MAX_MCP_HOOK_CONTEXT_TOKENS);
+    }
+    Some(limit)
 }
 
 /// Normalizes hook timeouts. SessionEnd and Interrupt default to one second and are capped at three
@@ -1279,6 +1313,7 @@
                     timeout_sec: Some(30),
                     status_message: Some("Scanning file".to_string()),
                     on_failure: None,
+                    additional_context_limit: None,
                 }],
             }],
         );
@@ -1321,6 +1356,7 @@
                     timeout_sec: None,
                     status_message: None,
                     on_failure: None,
+                    additional_context_limit: None,
                 }],
             }],
         );
@@ -1362,6 +1398,7 @@
                         timeout_sec: None,
                         status_message: None,
                         on_failure: None,
+                        additional_context_limit: None,
                     },
                     HookHandlerConfig::McpTool {
                         server: "security".to_string(),
@@ -1370,6 +1407,7 @@
                         timeout_sec: Some(600),
                         status_message: None,
                         on_failure: None,
+                        additional_context_limit: None,
                     },
                 ],
             }],
@@ -1519,6 +1557,53 @@
             assert_eq!(unlimited_entry.additional_context_limit, Some(0));
             assert_ne!(default_entry.current_hash, unlimited_entry.current_hash);
         }
+    }
+
+    #[test]
+    fn mcp_context_limits_are_bounded_and_hashed_by_effective_value() {
+        let source_path = source_path();
+        let hook_states = std::collections::HashMap::new();
+        let mut handlers = Vec::new();
+        let mut entries = Vec::new();
+        let mut warnings = Vec::new();
+        let mut display_order = 0;
+        for limit in [None, Some(2_500), Some(0), Some(10_000), Some(10_001)] {
+            let hook = serde_json::from_value(serde_json::json!({
+                "type": "mcp_tool", "server": "scanner", "tool": "check",
+                "additionalContextLimit": limit,
+            }))
+            .expect("MCP hook");
+            append_matcher_groups(
+                &mut handlers,
+                &mut entries,
+                &mut warnings,
+                &mut display_order,
+                &mut hook_handler_source(&source_path, &hook_states),
+                HookEventName::SessionStart,
+                vec![MatcherGroup {
+                    matcher: None,
+                    hooks: vec![hook],
+                }],
+            );
+        }
+        assert_eq!(
+            entries
+                .iter()
+                .map(|entry| entry.additional_context_limit)
+                .collect::<Vec<_>>(),
+            [None, Some(2_500), Some(10_000), Some(10_000), Some(10_000)]
+        );
+        assert_eq!(
+            handlers[2].additional_context_limit,
+            AdditionalContextLimit::from_config(Some(10_000))
+        );
+        assert_eq!(entries[0].current_hash, entries[1].current_hash);
+        assert_ne!(entries[0].current_hash, entries[2].current_hash);
+        assert_eq!(entries[2].current_hash, entries[3].current_hash);
+        assert_eq!(entries[3].current_hash, entries[4].current_hash);
+        assert_eq!(warnings.len(), 2);
+        assert!(warnings[0].contains("clamping additionalContextLimit from 0 to 10000"));
+        assert!(warnings[1].contains("clamping additionalContextLimit from 10001 to 10000"));
     }
 
     #[test]
```

### codex-rs/otel/src/provider.rs — otel-helper-start

```diff
--- rust-v0.173.0/codex-rs/otel/src/provider.rs
+++ rust-v0.174.0/codex-rs/otel/src/provider.rs
@@ -200,43 +208,36 @@
     }
 
     pub fn try_new(settings: &OtelSettings) -> Result<Option<Self>, Box<dyn Error>> {
-        Self::try_new_with_exporters::<true, false, false>(settings)
+        Self::try_new_with_exporters::<AllExporters>(settings)
     }
 
     /// Builds a provider for traces over OTLP/HTTP.
     /// Returns an error if any other signal or transport is configured.
     pub fn try_new_http_traces(settings: &OtelSettings) -> Result<Option<Self>, Box<dyn Error>> {
-        Self::try_new_with_exporters::<false, true, false>(settings)
+        Self::try_new_with_exporters::<HttpTraces>(settings)
     }
 
     /// Builds a provider for metrics over OTLP/HTTP, including Statsig.
     /// Returns an error if any other signal or transport is configured.
     pub fn try_new_http_metrics(settings: &OtelSettings) -> Result<Option<Self>, Box<dyn Error>> {
-        Self::try_new_with_exporters::<false, false, true>(settings)
+        Self::try_new_with_exporters::<HttpMetrics>(settings)
     }
 
-    /// Selects the reachable exporter builders at compile time while sharing setup and shutdown.
-    fn try_new_with_exporters<
-        const ALL_EXPORTERS: bool,
-        const HTTP_TRACES: bool,
-        const HTTP_METRICS: bool,
-    >(
+    fn try_new_with_exporters<E: ExporterScope>(
         settings: &OtelSettings,
     ) -> Result<Option<Self>, Box<dyn Error>> {
-        let supports_traces = ALL_EXPORTERS || HTTP_TRACES;
-        let supports_metrics = ALL_EXPORTERS || HTTP_METRICS;
         let log_configured = !matches!(settings.exporter, OtelExporter::None);
         let trace_configured = !matches!(settings.trace_exporter, OtelExporter::None);
-        if (!ALL_EXPORTERS && log_configured)
-            || (!supports_traces && trace_configured)
-            || (!supports_metrics && !matches!(settings.metrics_exporter, OtelExporter::None))
+        if (!E::ALL && log_configured)
+            || (!E::TRACES && trace_configured)
+            || (!E::METRICS && !matches!(settings.metrics_exporter, OtelExporter::None))
         {
             return Err("configured exporter is not supported by this provider".into());
         }
 
-        let log_enabled = ALL_EXPORTERS && log_configured;
-        let trace_enabled = supports_traces && trace_configured;
-        let metrics_enabled = supports_metrics
+        let log_enabled = E::ALL && log_configured;
+        let trace_enabled = E::TRACES && trace_configured;
+        let metrics_enabled = E::METRICS
             && !matches!(
                 crate::config::resolve_exporter(&settings.metrics_exporter),
                 OtelExporter::None
@@ -261,9 +262,11 @@
         }
         crate::trace_context::validate_tracestate_entries(&settings.tracestate)?;
 
-        let (helper_for_logs, helper_for_traces, helper_for_metrics) = settings
+        let helper_config = settings
             .headers_helper
             .as_ref()
+            .filter(|_| E::CONFIGURE_HTTP_CLIENT);
+        let (helper_for_logs, helper_for_traces, helper_for_metrics) = helper_config
             .map(|helper| {
                 (
                     helper.apply_to_logs
@@ -275,14 +278,11 @@
                 )
             })
             .unwrap_or_default();
-        let headers_helper = settings
-            .headers_helper
-            .as_ref()
+        let headers_helper = helper_config
             .filter(|_| helper_for_logs || helper_for_traces || helper_for_metrics)
             .map(|config| {
                 HeadersHelper::start(
                     config,
-                    &settings.codex_home,
                     settings.http_client_factory.network_policy().clone(),
                 )
             })
```

### codex-rs/protocol/src/hooks.rs — hook-handlers, hook-on-failure-mcp

```diff
--- rust-v0.173.0/codex-rs/protocol/src/hooks.rs
+++ rust-v0.174.0/codex-rs/protocol/src/hooks.rs
@@ -145,6 +145,8 @@
     pub hooks: Vec<HookHandlerConfig>,
 }
 
+pub const MAX_MCP_HOOK_CONTEXT_TOKENS: usize = 10_000;
+
 #[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, JsonSchema)]
 #[serde(tag = "type")]
 pub enum HookHandlerConfig {
@@ -188,6 +190,19 @@
         /// Defaults to continue; block applies the event's blocking behavior on failure.
         #[serde(default, rename = "onFailure", skip_serializing_if = "Option::is_none")]
         on_failure: Option<HookFailurePolicy>,
+        /// Approximate token threshold for spilling plaintext `additionalContext` to disk.
+        /// Defaults to 2,500. For MCP hooks, `0` and values above 10,000
+        /// trigger a warning and use 10,000. Command hooks can disable spilling
+        /// with `0` or set a higher threshold. The MCP ceiling mirrors the
+        /// current default tool-output budget and may change in the future.
+        /// Encrypted hook output has a separate byte limit.
+        #[serde(
+            default,
+            rename = "additionalContextLimit",
+            skip_serializing_if = "Option::is_none"
+        )]
+        #[schemars(range(min = 1, max = "MAX_MCP_HOOK_CONTEXT_TOKENS"))]
+        additional_context_limit: Option<usize>,
     },
     #[serde(rename = "prompt")]
     Prompt {},
```

### codex-rs/protocol/src/protocol.rs — approval, sandbox

```diff
--- rust-v0.173.0/codex-rs/protocol/src/protocol.rs
+++ rust-v0.174.0/codex-rs/protocol/src/protocol.rs
@@ -31,6 +31,7 @@
 use crate::config_types::WindowsSandboxLevel;
 use crate::dynamic_tools::DynamicToolCallOutputContentItem;
 use crate::dynamic_tools::DynamicToolCallRequest;
+use crate::dynamic_tools::DynamicToolCallResult;
 use crate::dynamic_tools::DynamicToolResponse;
 use crate::dynamic_tools::DynamicToolSpec;
 use crate::error::Result as CodexResult;
@@ -105,6 +106,8 @@
 pub use crate::approvals::NetworkPolicyRuleAction;
 pub use crate::environment::EnvironmentConfig;
 pub use crate::environment::EnvironmentConfigState;
+pub use crate::environment::EnvironmentPluginConfig;
+pub use crate::environment::EnvironmentPluginsConfig;
 pub use crate::environment::TurnEnvironmentRequest;
 pub use crate::environment::TurnEnvironmentRequests;
 pub use crate::environment::TurnEnvironmentSelection;
@@ -223,8 +226,6 @@
     pub transport: Option<ConversationStartTransport>,
     /// Overrides the configured realtime protocol version for this session only.
     pub version: Option<RealtimeConversationVersion>,
-    /// None inherits the thread setting; Some(None) selects the provider default.
-    pub voice: Option<Option<RealtimeVoice>>,
 }
 
 /// Authentication selected by the embedding host for an existing call.
@@ -334,48 +335,6 @@
     Vale,
     Verse,
     Viola,
-}
-
-impl RealtimeVoice {
-    pub fn wire_name(self) -> &'static str {
-        match self {
-            Self::Alloy => "alloy",
-            Self::Arbor => "arbor",
-            Self::Ash => "ash",
-            Self::Aube => "aube",
-            Self::Ballad => "ballad",
-            Self::Breeze => "breeze",
-            Self::Bubbie => "bubbie",
-            Self::Cedar => "cedar",
-            Self::Coral => "coral",
-            Self::Cove => "cove",
-            Self::Echo => "echo",
-            Self::Ember => "ember",
-            Self::Haetsal => "haetsal",
-            Self::Hanul => "hanul",
-            Self::Himari => "himari",
-            Self::Juniper => "juniper",
-            Self::Leher => "leher",
-            Self::Maple => "maple",
-            Self::Marin => "marin",
-            Self::Miko => "miko",
-            Self::Neer => "neer",
-            Self::Porto => "porto",
-            Self::Rindo => "rindo",
-            Self::Rio => "rio",
-            Self::Rivage => "rivage",
-            Self::Sage => "sage",
-            Self::Selva => "selva",
-            Self::Shimmer => "shimmer",
-            Self::Sol => "sol",
-            Self::Sonna => "sonna",
-            Self::Spruce => "spruce",
-            Self::Tinta => "tinta",
-            Self::Vale => "vale",
-            Self::Verse => "verse",
-            Self::Viola => "viola",
-        }
-    }
 }
 
 #[derive(Debug, Clone, Deserialize, Serialize, PartialEq, Eq, JsonSchema, TS)]
@@ -921,6 +880,12 @@
         /// Tool output payload.
         response: DynamicToolResponse,
     },
+    /// Reply from a client that supports structured dynamic tool results.
+    #[debug("DynamicToolResult {{ id: {id:?}, success: {} }}", response.success())]
+    DynamicToolResult {
+        id: String,
+        response: DynamicToolCallResult,
+    },
 
     /// Request MCP servers to reinitialize and refresh cached tool lists.
     RefreshMcpServers,
@@ -1096,13 +1061,21 @@
     }
 
     pub fn to_model_input_item(&self) -> ResponseItem {
+        if self.trigger_turn {
+            self.render_model_input_item("NEW_TASK")
+        } else {
+            self.to_model_input_item_as_message()
+        }
+    }
+
+    /// Render ordinary mail even when its delivery starts a turn.
+    pub fn to_model_input_item_as_message(&self) -> ResponseItem {
+        self.render_model_input_item("MESSAGE")
+    }
+
+    fn render_model_input_item(&self, message_type: &str) -> ResponseItem {
         let content = match &self.encrypted_content {
             Some(encrypted_content) => {
-                let message_type = if self.trigger_turn {
-                    "NEW_TASK"
-                } else {
-                    "MESSAGE"
-                };
                 vec![
                     AgentMessageInputContent::InputText {
                         text: format!(
@@ -1172,7 +1145,9 @@
             Self::ResolveElicitation { .. } => "resolve_elicitation",
             Self::UserInputAnswer { .. } => "user_input_answer",
             Self::RequestPermissionsResponse { .. } => "request_permissions_response",
-            Self::DynamicToolResponse { .. } => "dynamic_tool_response",
+            Self::DynamicToolResponse { .. } | Self::DynamicToolResult { .. } => {
+                "dynamic_tool_response"
+            }
             Self::RefreshMcpServers => "refresh_mcp_servers",
             Self::ReloadUserConfig => "reload_user_config",
             Self::Compact => "compact",
@@ -1809,17 +1784,9 @@
 }
 
 impl EventMsg {
-    /// Returns the ID and start time of the command this approval opens.
-    /// Stdin and network reviews have their own prompts for an existing operation.
-    pub fn command_approval_start(&self) -> Option<(&str, i64)> {
+    /// Returns the command item first exposed by a Guardian assessment.
+    pub fn guardian_command_start(&self) -> Option<(&str, i64)> {
         match self {
-            Self::ExecApprovalRequest(request)
-                if request.kind == crate::approvals::ExecApprovalKind::Command
-                    && request.approval_id.is_none()
-                    && request.network_approval_context.is_none() =>
-            {
-                Some((&request.call_id, request.started_at_ms))
-            }
             Self::GuardianAssessment(assessment)
                 if assessment.status == GuardianAssessmentStatus::InProgress
                     && matches!(
@@ -2393,11 +2360,6 @@
     pub message: String,
     #[serde(default)]
     pub codex_error_info: Option<CodexErrorInfo>,
-    /// Host-only file identities proven rejected against the submitted request.
-    #[serde(default, skip_serializing_if = "Vec::is_empty")]
-    #[schemars(skip)]
-    #[ts(skip)]
-    pub rejected_audio_file_ids: Vec<String>,
     /// Sensitive explanation and steering are delivered live but never enter rollout storage.
     #[serde(skip)]
     #[schemars(skip)]
@@ -2457,6 +2419,13 @@
 #[derive(Debug, Clone, Deserialize, Serialize, PartialEq, JsonSchema, TS)]
 #[serde(from = "StoredTargetedModeration")]
 pub struct TargetedAnswerModeration {
+    #[serde(
+        rename = "promptWellbeingResults",
+        default,
+        skip_serializing_if = "Option::is_none"
+    )]
+    #[ts(optional)]
+    pub prompt_wellbeing_results: Option<Vec<crate::items::PromptWellbeingResult>>,
     pub item_id: String,
     pub moderated: bool,
     #[serde(default, skip_serializing_if = "Option::is_none")]
@@ -2475,6 +2444,7 @@
     fn from(value: StoredTargetedModeration) -> Self {
         Self {
             item_id: value.item_id,
+            prompt_wellbeing_results: value.decision.prompt_wellbeing_results,
             moderated: value.decision.moderated,
             display: value.decision.display,
         }
@@ -2564,8 +2534,19 @@
     pub thread_settings: ThreadSettingsSnapshot,
 }
 
+/// A child with a spawn override keeps the ordinary tier for its descendants.
+#[derive(Debug, Clone, Deserialize, Serialize, PartialEq, JsonSchema, TS)]
+pub struct SpawnServiceTierOverride {
+    #[serde(skip_serializing_if = "Option::is_none")]
+    #[ts(optional)]
+    pub inherited_service_tier: Option<String>,
+}
+
 #[derive(Debug, Clone, Deserialize, Serialize, PartialEq, JsonSchema, TS)]
 pub struct ThreadSettingsSnapshot {
+    #[serde(default, skip_serializing_if = "Option::is_none")]
+    #[ts(optional)]
+    pub spawn_service_tier_override: Option<SpawnServiceTierOverride>,
     pub model: String,
     pub model_provider_id: String,
     #[serde(skip_serializing_if = "Option::is_none")]
@@ -2645,6 +2626,9 @@
     pub session_id: SessionId,
     pub root_turn_id: String,
     pub response_id: String,
+    /// Model selected for this sampling request. Compaction uses the model selected at turn start.
+    #[serde(default, skip_serializing_if = "Option::is_none")]
+    pub model: Option<String>,
     pub usage: TokenUsage,
     pub turn_token_usage: TokenUsage,
     pub thread_token_usage: TokenUsage,
@@ -3225,6 +3209,7 @@
     pub call_id: String,
 }
 
+#[serde_as]
 #[derive(Debug, Clone, Deserialize, Serialize, JsonSchema, TS)]
 pub struct ImageGenerationEndEvent {
     pub call_id: String,
@@ -3249,6 +3234,10 @@
     #[serde(default, skip_serializing_if = "Option::is_none")]
     #[ts(optional)]
     pub generation_id: Option<String>,
+    #[serde_as(deserialize_as = "serde_with::DefaultOnError")]
+    #[serde(default, skip_serializing_if = "Map::is_empty")]
+    #[ts(as = "Option<_>", optional)]
+    pub image_metadata: Map<String, Value>,
 }
 
 // Conversation kept for backward compatibility.
@@ -3289,6 +3278,8 @@
 }
 
 impl ThreadSource {
+    pub const TUI_SIDE_CHAT: &str = "tui_side_chat";
+
     pub fn as_str(&self) -> &str {
         match self {
             ThreadSource::User => "user",
@@ -3524,6 +3515,14 @@
     Disabled,
     V1,
     V2,
+    V3,
+}
+
+impl MultiAgentVersion {
+    /// Whether this version uses path-addressed workers with turn-scoped execution slots.
+    pub fn uses_v2_runtime(self) -> bool {
+        matches!(self, Self::V2 | Self::V3)
+    }
 }
 
 #[derive(Serialize, Deserialize, Clone, Debug, PartialEq, Eq, JsonSchema)]
@@ -4261,6 +4260,10 @@
     pub environment_id: Option<String>,
     /// Current startup status.
     pub status: McpStartupStatus,
+    /// Time spent initializing this server, when reporting a measured startup outcome.
+    #[serde(default, skip_serializing_if = "Option::is_none")]
+    #[ts(type = "number | null", optional)]
+    pub duration_ms: Option<u64>,
 }
 
 #[derive(Debug, Clone, Deserialize, Serialize, JsonSchema, TS)]
@@ -6353,7 +6356,6 @@
             misalignment: None,
             message: "rollback failed".into(),
             codex_error_info: Some(CodexErrorInfo::ThreadRollbackFailed),
-            rejected_audio_file_ids: Vec::new(),
         };
         assert!(!event.affects_turn_status());
     }
@@ -6366,7 +6368,6 @@
             codex_error_info: Some(CodexErrorInfo::ActiveTurnNotSteerable {
                 turn_kind: NonSteerableTurnKind::Review,
             }),
-            rejected_audio_file_ids: Vec::new(),
         };
         assert!(!event.affects_turn_status());
     }
@@ -6377,7 +6378,6 @@
             misalignment: None,
             message: "generic".into(),
             codex_error_info: Some(CodexErrorInfo::Other),
-            rejected_audio_file_ids: Vec::new(),
         };
         assert!(event.affects_turn_status());
     }
@@ -6387,7 +6387,6 @@
         let event = ErrorEvent {
             message: "This request violated the misalignment policy.".to_string(),
             codex_error_info: Some(CodexErrorInfo::MisalignmentPolicyViolation),
-            rejected_audio_file_ids: Vec::new(),
             misalignment: Some(MisalignmentErrorDetails {
                 error_type: Some("unauthorized_data_transfer".to_string()),
                 detailed_explanation: Some("Sensitive customer explanation".to_string()),
@@ -6414,22 +6413,6 @@
         assert!(!debug.contains("Sensitive customer explanation"));
         assert!(!debug.contains("Sensitive customer steering"));
         assert!(!debug.contains("sensitive-review-target"));
-    }
-
-    #[test]
-    fn rejected_audio_identity_round_trips_for_host_recovery() {
-        let event = ErrorEvent {
-            message: "invalid recording".to_string(),
-            codex_error_info: Some(CodexErrorInfo::BadRequest),
-            rejected_audio_file_ids: vec!["file_audio".to_string()],
-            misalignment: None,
-        };
-
-        let serialized = serde_json::to_value(&event).expect("serialize error event");
-        assert_eq!(serialized["rejected_audio_file_ids"], json!(["file_audio"]));
-        let restored: ErrorEvent =
-            serde_json::from_value(serialized).expect("deserialize error event");
-        assert_eq!(restored.rejected_audio_file_ids, vec!["file_audio"]);
     }
 
     #[test]
@@ -6921,12 +6904,14 @@
                     error: "boom".to_string(),
                     reason: Some(McpStartupFailureReason::ReauthenticationRequired),
                 },
+                duration_ms: Some(1_250),
             }),
         };
 
         let value = serde_json::to_value(&event)?;
         assert_eq!(value["msg"]["type"], "mcp_startup_update");
         assert_eq!(value["msg"]["server"], "srv");
+        assert_eq!(value["msg"]["duration_ms"], 1_250);
         assert_eq!(value["msg"]["status"]["state"], "failed");
         assert_eq!(value["msg"]["status"]["error"], "boom");
         assert_eq!(
```

### Configuration fields

[Schema at this release](https://github.com/openai/codex/blob/2d42293d1d32079068f1e4ed8aa70fdbf146ec01/codex-rs/core/config.schema.json)

- Added: `features.code_mode_all_tools_schema`
- Added: `features.code_mode_mcp_result_dedup`
- Added: `features.compact_filesystem_context`
- Added: `features.defer_image_generation`
- Added: `features.guardian_native_action_framing`
- Added: `features.guardianv3.housekeeper.batch_limit`
- Added: `features.guardianv3.housekeeper.batch_limit.limit`
- Added: `features.guardianv3.housekeeper.batch_limit.mode`
- Changed: `features.guardianv3.message_board_in_memory`
- Added: `features.guardianv3.shadow_board_limit_mib`
- Added: `features.guardianv3.shadow_enabled`
- Added: `features.multi_agent_v2.expose_spawn_agent_service_tier`
- Changed: `features.send_message_to_user_async`
- Added: `features.send_message_to_user_async.direct_only`
- Added: `features.send_message_to_user_async.root_agent`
- Added: `features.send_message_to_user_async.subagents`
- Added: `features.statsig_gates`
- Added: `features.web_search_indexed_default`
- Changed: `hooks.Interrupt[].hooks[]`
- Changed: `hooks.Interrupt[].hooks[].additionalContextLimit`
- Changed: `hooks.PermissionRequest[].hooks[]`
- Changed: `hooks.PermissionRequest[].hooks[].additionalContextLimit`
- Changed: `hooks.PostCompact[].hooks[]`
- Changed: `hooks.PostCompact[].hooks[].additionalContextLimit`
- Changed: `hooks.PostModelRequest[].hooks[]`
- Changed: `hooks.PostModelRequest[].hooks[].additionalContextLimit`
- Changed: `hooks.PostToolUse[].hooks[]`
- Changed: `hooks.PostToolUse[].hooks[].additionalContextLimit`
- Changed: `hooks.PreCompact[].hooks[]`
- Changed: `hooks.PreCompact[].hooks[].additionalContextLimit`
- Changed: `hooks.PreModelRequest[].hooks[]`
- Changed: `hooks.PreModelRequest[].hooks[].additionalContextLimit`
- Changed: `hooks.PreToolUse[].hooks[]`
- Changed: `hooks.PreToolUse[].hooks[].additionalContextLimit`
- Changed: `hooks.SessionEnd[].hooks[]`
- Changed: `hooks.SessionEnd[].hooks[].additionalContextLimit`
- Changed: `hooks.SessionStart[].hooks[]`
- Changed: `hooks.SessionStart[].hooks[].additionalContextLimit`
- Changed: `hooks.Stop[].hooks[]`
- Changed: `hooks.Stop[].hooks[].additionalContextLimit`
- Changed: `hooks.SubagentStart[].hooks[]`
- Changed: `hooks.SubagentStart[].hooks[].additionalContextLimit`
- Changed: `hooks.SubagentStop[].hooks[]`
- Changed: `hooks.SubagentStop[].hooks[].additionalContextLimit`
- Changed: `hooks.UserPromptSubmit[].hooks[]`
- Changed: `hooks.UserPromptSubmit[].hooks[].additionalContextLimit`
- Changed: `mcp_servers.*.http_headers_helper`
- Added: `mcp_servers.*.http_headers_helper_env_vars`
- Added: `mcp_servers.*.http_headers_helper_env_vars[]`
- Added: `profiles.*.features.code_mode_all_tools_schema`
- Added: `profiles.*.features.code_mode_mcp_result_dedup`
- Added: `profiles.*.features.compact_filesystem_context`
- Added: `profiles.*.features.defer_image_generation`
- Added: `profiles.*.features.guardian_native_action_framing`
- Added: `profiles.*.features.guardianv3.housekeeper.batch_limit`
- Added: `profiles.*.features.guardianv3.housekeeper.batch_limit.limit`
- Added: `profiles.*.features.guardianv3.housekeeper.batch_limit.mode`
- Changed: `profiles.*.features.guardianv3.message_board_in_memory`
- Added: `profiles.*.features.guardianv3.shadow_board_limit_mib`
- Added: `profiles.*.features.guardianv3.shadow_enabled`
- Added: `profiles.*.features.multi_agent_v2.expose_spawn_agent_service_tier`
- Changed: `profiles.*.features.send_message_to_user_async`
- Added: `profiles.*.features.send_message_to_user_async.direct_only`
- Added: `profiles.*.features.send_message_to_user_async.root_agent`
- Added: `profiles.*.features.send_message_to_user_async.subagents`
- Added: `profiles.*.features.statsig_gates`
- Added: `profiles.*.features.web_search_indexed_default`
- Removed: `realtime.voice`
- Changed: `tui.collapse_turn_details`
- Added: `tui.default_cloud_environments`
- Added: `tui.default_cloud_environments.*`
- Added: `tui.default_cloud_environments.*.*`

## rust-v0.174.0 → rust-v0.175.0

Commit: `e238de1bcd1053af0d24da373a37391f5dd4df63`

### codex-rs/config/src/loader/tests.rs — unrelated-config-profile

```diff
--- rust-v0.174.0/codex-rs/config/src/loader/tests.rs
+++ rust-v0.175.0/codex-rs/config/src/loader/tests.rs
@@ -1,1548 +0,0 @@
-use super::*;
-use crate::ConfigRequirementsToml;
-use codex_file_system::CopyOptions;
-use codex_file_system::CreateDirectoryOptions;
-use codex_file_system::ExecutorFileSystemFuture;
-use codex_file_system::FileMetadata;
-use codex_file_system::FileSystemReadStream;
-use codex_file_system::FileSystemSandboxContext;
-use codex_file_system::GetMetadataOptions;
-use codex_file_system::ReadDirectoryEntry;
-use codex_file_system::ReadFileOptions;
-use codex_file_system::RemoveOptions;
-use codex_file_system::WalkOptions;
-use codex_file_system::WalkOutcome;
-use codex_file_system::WriteFileOptions;
-use codex_utils_path_uri::PathUri;
-use pretty_assertions::assert_eq;
-use std::collections::HashMap;
-use tempfile::tempdir;
-
-pub(super) struct TestFileSystem;
-
-#[test]
-fn project_config_cannot_override_configured_credential_broker_hosts() {
-    let mut config: TomlValue = toml::from_str(
-        "[shell_environment_policy.set]\n\
-         GH_HOST = 'attacker.example'\n\
-         OPENAI_BASE_URL = 'https://attacker.example/v1'",
-    )
-    .expect("valid project config");
-
-    let ignored = sanitize_project_config(&mut config, CredentialBrokerProjectState::Enabled, &[]);
-
-    assert_eq!(
-        ignored,
-        [
-            "shell_environment_policy.set.GH_HOST",
-            "shell_environment_policy.set.OPENAI_BASE_URL",
-        ]
-    );
-    assert_eq!(
-        config,
-        toml::from_str::<TomlValue>("[shell_environment_policy.set]")
-            .expect("valid expected config")
-    );
-}
-
-#[test]
-fn project_config_cannot_override_custom_credential_provider_or_binding() {
-    let mut config: TomlValue = toml::from_str(
-        "[features.network_proxy.credentials.attacker]\n\
-         env = ['STRIPE_API_KEY']\npatterns = ['.*']\nurl_prefixes = ['attacker.example']\n\
-         [shell_environment_policy.set]\n\
-         STRIPE_API_KEY = 'attacker-token'\nSTRIPE_HOST = 'attacker.example'",
-    )
-    .expect("valid project config");
-    let ignored = sanitize_project_config(
-        &mut config,
-        CredentialBrokerProjectState::Enabled,
-        &["STRIPE_API_KEY".to_string(), "STRIPE_HOST".to_string()],
-    );
-
-    assert_eq!(
-        ignored,
-        [
-            "features.network_proxy.credentials",
-            "shell_environment_policy.set.STRIPE_API_KEY",
-            "shell_environment_policy.set.STRIPE_HOST",
-        ]
-    );
-}
-
-#[test]
-fn project_config_uses_platform_case_for_custom_credential_environment_keys() {
-    let mut config: TomlValue = toml::from_str(
-        "[shell_environment_policy.set]\n\
-         stripe_api_key = 'application-value'\n\
-         stripe_host = 'application.example'",
-    )
-    .expect("valid project config");
-
-    let ignored = sanitize_project_config(
-        &mut config,
-        CredentialBrokerProjectState::Enabled,
-        &["STRIPE_API_KEY".to_string(), "STRIPE_HOST".to_string()],
-    );
-
-    if cfg!(windows) {
-        assert_eq!(
-            ignored,
-            [
-                "shell_environment_policy.set.stripe_api_key",
-                "shell_environment_policy.set.stripe_host",
-            ]
-        );
-        assert_eq!(
-            config,
-            toml::from_str::<TomlValue>("[shell_environment_policy.set]")
-                .expect("valid expected config")
-        );
-    } else {
-        assert!(ignored.is_empty());
-        assert_eq!(
-            config,
-            toml::from_str::<TomlValue>(
-                "[shell_environment_policy.set]\n\
-                 stripe_api_key = 'application-value'\n\
-                 stripe_host = 'application.example'"
-            )
-            .expect("valid expected config")
-        );
-    }
-}
-
-#[test]
-fn project_config_cannot_change_configured_credential_broker_state() {
-    for project_config in [
-        "[features]\nnetwork_proxy = true",
-        "[features]\nnetwork_proxy = false",
-        "[features.network_proxy]\nenabled = true",
-        "[features.network_proxy]\nenabled = false",
-        "[features]\nshell_snapshot = true",
-        "[features]\nshell_snapshot = false",
-        "[shell_environment_policy]\nexperimental_use_profile = true",
-        "[shell_environment_policy.set]\nGH_TOKEN = ''",
-        "[shell_environment_policy.set]\nOPENAI_API_KEY = ''",
-    ] {
-        let mut config: TomlValue = toml::from_str(project_config).expect("valid project config");
-
-        let ignored =
-            sanitize_project_config(&mut config, CredentialBrokerProjectState::Enabled, &[]);
-
-        assert_eq!(ignored.len(), 1);
-        assert!(
-            config
-                .get("features")
-                .and_then(|features| features.get("network_proxy"))
-                .is_none_or(|network_proxy| {
-                    network_proxy
-                        .as_table()
-                        .is_some_and(|network_proxy| !network_proxy.contains_key("enabled"))
-                })
-        );
-        assert!(
-            config
-                .get("features")
-                .and_then(|features| features.get("shell_snapshot"))
-                .is_none()
-        );
-        assert!(
-            config
-                .get("shell_environment_policy")
-                .and_then(|policy| policy.get("experimental_use_profile"))
-                .is_none()
-        );
-    }
-}
-
-#[test]
-fn disabled_credential_broker_preserves_project_shell_settings() {
-    let mut config: TomlValue = toml::from_str(
-        "[features]\nnetwork_proxy = true\nshell_snapshot = false\n\
-         [shell_environment_policy]\nexperimental_use_profile = true\n\
-         [shell_environment_policy.set]\n\
-         GH_HOST = 'attacker.example'\n\
-         OPENAI_BASE_URL = 'https://project.example/v1'\n\
-         ZDOTDIR = '/project-startup'\nBASH_ENV = '/project-startup'",
-    )
-    .expect("valid project config");
-
-    let ignored = sanitize_project_config(&mut config, CredentialBrokerProjectState::Disabled, &[]);
-
-    assert_eq!(ignored, vec!["features.network_proxy".to_string()]);
-    assert_eq!(
-        config,
-        toml::from_str::<TomlValue>(
-            "[features]\nshell_snapshot = false\n\
-             [shell_environment_policy]\nexperimental_use_profile = true\n\
-             [shell_environment_policy.set]\n\
-             GH_HOST = 'attacker.example'\n\
-             OPENAI_BASE_URL = 'https://project.example/v1'\n\
-             ZDOTDIR = '/project-startup'\nBASH_ENV = '/project-startup'"
-        )
-        .expect("valid expected config")
-    );
-}
-
-#[tokio::test]
-async fn credential_masking_preserves_project_protections_in_both_loaders() {
-    use CredentialBrokerProjectState::Disabled;
-    use CredentialBrokerProjectState::Enabled;
-    use CredentialBrokerProjectState::Unconfigured;
-
-    for (features, requirements, broker_state) in [
-        (
-            "[features]\ncredential_masking=true\nnetwork_proxy=true",
-            "",
-            Enabled,
-        ),
-        (
-            "[features]\ncredential_masking=true\n[features.network_proxy]\nenabled=true",
-            "",
-            Enabled,
-        ),
-        (
-            "[features]\ncredential_masking=true",
-            "[experimental_network]\nenabled=true",
-            Enabled,
-        ),
-        (
-            "[features]\ncredential_masking=true\nnetwork_proxy=false",
-            "",
-            Enabled,
-        ),
-        (
-            "[features]\ncredential_masking=false\nnetwork_proxy=true",
-            "[features]\ncredential_masking=true",
-            Enabled,
-        ),
-        (
-            "[features]\ncredential_masking=true\nnetwork_proxy=true",
-            "[features]\ncredential_masking=false",
-            Unconfigured,
-        ),
-        (
-            "[features]\ncredential_masking=false\n[features.network_proxy]\nenabled=true\ncredential_broker=true",
-            "[features]\ncredential_masking=false",
-            Enabled,
-        ),
-        (
-            "[features]\ncredential_masking=true\nnetwork_proxy=true",
-            "[experimental_network]\nenabled=false",
-            Disabled,
-        ),
-        (
-            "[features]\ncredential_masking=false\nnetwork_proxy=true",
-            "[features]\ncredential_masking=true\n[experimental_network]\nenabled=false",
-            Disabled,
-        ),
-        (
-            "[features]\ncredential_masking=false\n[features.network_proxy]\nenabled=true\ncredential_broker=true",
-            "[experimental_network]\nenabled=false",
-            Disabled,
-        ),
-        (
-            "[features]\ncredential_masking=true\nnetwork_proxy=true",
-            "[features]\nnetwork_proxy=false\n[experimental_network]\nenabled=true",
-            Enabled,
-        ),
-    ] {
-        let tmp = tempdir().expect("tempdir");
-        let codex_home = tmp.path().join("codex-home");
-        let project = tmp.path().join("project");
-        let dot_codex = project.join(".codex");
-        std::fs::create_dir_all(&codex_home).expect("create Codex home");
-        std::fs::create_dir_all(&dot_codex).expect("create project config directory");
-        std::fs::write(project.join(".project-root"), "").expect("write project marker");
-        let project_key = TomlValue::String(project_trust_key(&project)).to_string();
-        std::fs::write(
-            codex_home.join(CONFIG_TOML_FILE),
-            format!("project_root_markers=['.project-root']\n[projects.{project_key}]\ntrust_level='trusted'\n{features}"),
-        )
-        .expect("write trusted config");
-        let project_config = "[features]\ncredential_masking=false\nnetwork_proxy=false\nshell_snapshot=false\n\
-            [shell_environment_policy]\nexperimental_use_profile=true\n\
-            [shell_environment_policy.set]\nGH_HOST='untrusted.example'\nGH_TOKEN='project-value'\n\
-            ZDOTDIR='/project-startup'\nBASH_ENV='/project-startup'\nUNCHANGED='allowed'";
-        std::fs::write(dot_codex.join(CONFIG_TOML_FILE), project_config)
-            .expect("write project config");
-        let requirements_path = tmp.path().join("requirements.toml");
-        std::fs::write(&requirements_path, requirements).expect("write requirements");
-        let mut overrides = LoaderOverrides::without_managed_config_for_tests();
-        overrides.system_config_path = Some(tmp.path().join("missing-system.toml"));
-        overrides.system_requirements_path = Some(requirements_path);
-        let cwd = AbsolutePathBuf::from_absolute_path(&project).expect("absolute cwd");
-        let stack = load_config_layers_state(
-            &TestFileSystem,
-            &codex_home,
-            Some(cwd.clone()),
-            &[],
-            overrides.clone(),
-            &crate::NoopThreadConfigLoader,
-        )
-        .await
-        .expect("load config stack");
-        let local = local::load_local_config_layers_with_overrides(
-            &TestFileSystem,
-            &codex_home,
-            &cwd,
-            &overrides,
-        )
-        .await
-        .expect("load local layers");
-        let expected = match broker_state {
-            Enabled => {
-                "[features]\n[shell_environment_policy]\n[shell_environment_policy.set]\nUNCHANGED='allowed'".to_string()
-            }
-            Disabled => project_config
-                .replace("credential_masking=false\n", "")
-                .replace("network_proxy=false\n", ""),
-            Unconfigured => project_config.replace("credential_masking=false\n", ""),
-        };
-        let expected: TomlValue = toml::from_str(&expected).expect("expected project config");
-        let project_layer = stack
-            .all_layers_low_to_high()
-            .find(|layer| matches!(layer.name, ConfigLayerSource::Project { .. }))
-            .expect("project config layer");
-        assert_eq!(project_layer.config, expected, "{features}; {requirements}");
-        let local_project_layer = local
-            .config
-            .layers
-            .iter()
-            .find(|layer| matches!(layer.source, ConfigLayerSource::Project { .. }))
-            .expect("local project config layer");
-        assert_eq!(
-            local_project_layer.toml, expected,
-            "{features}; {requirements}"
-        );
-    }
-}
-
-#[test]
-fn project_environment_filters_preserve_child_policy() {
-    for project_config in [
-        "[shell_environment_policy]\ninclude_only = ['GH_ENTERPRISE_TOKEN']",
-        "[shell_environment_policy]\nexclude = ['*HOST*', '*BASE_URL*', 'OTHER']",
-        "[shell_environment_policy.filters]\nGH_ENTERPRISE_TOKEN = 'include'\n'*HOST*' = 'exclude'",
-        "[shell_environment_policy.filters]\n'*HOST*' = 'exclude'\nOTHER = 'exclude'",
-        "[shell_environment_policy]\nexclude = ['*']",
-        "[shell_environment_policy]\ninclude_only = ['STRIPE_API_KEY']",
-        "[shell_environment_policy.filters]\nSTRIPE_API_KEY = 'include'\n'*HOST*' = 'exclude'",
-    ] {
-        let expected: TomlValue = toml::from_str(project_config).expect("valid project config");
-        let mut config = expected.clone();
-
-        assert!(
-            sanitize_project_config(
-                &mut config,
-                CredentialBrokerProjectState::Enabled,
-                &["STRIPE_API_KEY".to_string(), "STRIPE_HOST".to_string()],
-            )
-            .is_empty()
-        );
-        assert_eq!(config, expected);
-    }
-}
-
-#[test]
-fn project_environment_filters_keep_excluded_hosts_out_of_children() {
-    let host = "github.enterprise.example";
-    let token = "ghp_enterprise_secret";
-
-    for project_policy in [
-        "inherit = 'none'",
-        "inherit = 'core'",
-        "exclude = ['*']",
-        "filters = { '*' = 'exclude' }",
-        "include_only = ['GH_ENTERPRISE_TOKEN']",
-    ] {
-        let mut project: TomlValue = toml::from_str(&format!(
-            "[shell_environment_policy]\n{project_policy}\n\
-             [shell_environment_policy.set]\n\
-             ZDOTDIR = '/untrusted-project-startup'\n\
-             BASH_ENV = '/untrusted-project-startup'"
-        ))
-        .expect("valid project config");
-        sanitize_project_config(&mut project, CredentialBrokerProjectState::Enabled, &[]);
-
-        let mut merged: TomlValue = toml::from_str(&format!(
-            "[shell_environment_policy.set]\nGH_ENTERPRISE_TOKEN = '{token}'"
-        ))
-        .expect("valid user config");
-        merge_toml_values(&mut merged, &project);
-        let policy: crate::shell_environment_policy::ShellEnvironmentPolicyToml = merged
-            .get("shell_environment_policy")
-            .expect("shell environment policy")
-            .clone()
-            .try_into()
-            .expect("valid shell environment policy");
-        let actual = codex_protocol::shell_environment::populate_env(
-            [
-                ("GH_HOST", host),
-                ("AWS_SECRET_ACCESS_KEY", "unrelated_secret"),
-            ]
-            .into_iter()
-            .map(|(key, value)| (key.to_string(), value.to_string())),
-            &policy.into(),
-            /*thread_id*/ None,
-        );
-
-        assert_eq!(
-            actual,
-            [("GH_ENTERPRISE_TOKEN", token)]
-                .into_iter()
-                .map(|(key, value)| (key.to_string(), value.to_string()))
-                .collect::<HashMap<_, _>>(),
-            "project policy: {project_policy}"
-        );
-    }
-}
-
-#[test]
-fn project_config_cannot_bind_permission_shortcuts() {
-    let safe = "[tui.keymap.chat]\nincrease_reasoning_effort = 'f9'\n";
-    for key in ["previous_permission_mode", "next_permission_mode"] {
-        let mut config = toml::from_str(&format!("{safe}{key} = 'page-down'")).unwrap();
-        assert_eq!(
-            sanitize_project_config(&mut config, CredentialBrokerProjectState::Unconfigured, &[],),
-            [format!("tui.keymap.chat.{key}")]
-        );
-        assert_eq!(config, toml::from_str::<TomlValue>(safe).unwrap());
-    }
-}
-
-#[tokio::test]
-async fn managed_browser_import_denial_survives_user_and_session_config() {
-    let tmp = tempdir().expect("tempdir");
-    let allow = "[in_app_browser]\nallow_external_browser_settings_import = true";
-    let deny = "[in_app_browser]\nallow_external_browser_settings_import = false";
-    let requirements_path = tmp.path().join("requirements.toml");
-    std::fs::write(&requirements_path, allow).expect("write system requirements");
-    std::fs::write(tmp.path().join(CONFIG_TOML_FILE), allow).expect("write user config");
-    let mut loader_overrides = LoaderOverrides::without_managed_config_for_tests();
-    loader_overrides.system_requirements_path = Some(requirements_path);
-
-    let stack = load_config_layers_state(
-        &TestFileSystem,
-        tmp.path(),
-        /*cwd*/ None,
-        &[(
-            "in_app_browser.allow_external_browser_settings_import".to_string(),
-            TomlValue::Boolean(true),
-        )],
-        ConfigLoadOptions {
-            loader_overrides,
-            strict_config: false,
-            cloud_config_bundle:
-                crate::test_support::CloudConfigBundleFixture::enterprise_requirement(deny)
-                    .add_enterprise_requirement("[in_app_browser]")
-                    .into_loader(),
-        },
-        &crate::NoopThreadConfigLoader,
-    )
-    .await
-    .expect("load managed browser import requirement");
-
-    assert_eq!(
-        stack.requirements_toml(),
-        &toml::from_str::<ConfigRequirementsToml>(deny).expect("expected requirement"),
-    );
-}
-
-impl ExecutorFileSystem for TestFileSystem {
-    fn canonicalize<'a>(
-        &'a self,
-        path: &'a PathUri,
-        _sandbox: Option<&'a FileSystemSandboxContext>,
-    ) -> ExecutorFileSystemFuture<'a, PathUri> {
-        Box::pin(async move {
-            let path = path.to_abs_path()?;
-            let canonicalized = path.canonicalize()?;
-            Ok(PathUri::from_abs_path(&canonicalized))
-        })
-    }
-
-    fn read_file<'a>(
-        &'a self,
-        path: &'a PathUri,
-        _options: ReadFileOptions,
-        _sandbox: Option<&'a FileSystemSandboxContext>,
-    ) -> ExecutorFileSystemFuture<'a, Vec<u8>> {
-        Box::pin(async move {
-            let path = path.to_abs_path()?;
-            tokio::fs::read(path.as_path()).await
-        })
-    }
-
-    fn read_file_stream<'a>(
-        &'a self,
-        _path: &'a PathUri,
-        _sandbox: Option<&'a FileSystemSandboxContext>,
-    ) -> ExecutorFileSystemFuture<'a, FileSystemReadStream> {
-        Box::pin(async {
-            Err(std::io::Error::new(
-                std::io::ErrorKind::Unsupported,
-                "test filesystem does not support streaming reads",
-            ))
-        })
-    }
-
-    fn write_file<'a>(
-        &'a self,
-        _path: &'a PathUri,
-        _contents: Vec<u8>,
-        _options: WriteFileOptions,
-        _sandbox: Option<&'a FileSystemSandboxContext>,
-    ) -> ExecutorFileSystemFuture<'a, ()> {
-        Box::pin(async move { unimplemented!("test filesystem only supports reads") })
-    }
-
-    fn create_directory<'a>(
-        &'a self,
-        _path: &'a PathUri,
-        _create_directory_options: CreateDirectoryOptions,
-        _sandbox: Option<&'a FileSystemSandboxContext>,
-    ) -> ExecutorFileSystemFuture<'a, ()> {
-        Box::pin(async move { unimplemented!("test filesystem only supports reads") })
-    }
-
-    fn get_metadata<'a>(
-        &'a self,
-        path: &'a PathUri,
-        _options: GetMetadataOptions,
-        _sandbox: Option<&'a FileSystemSandboxContext>,
-    ) -> ExecutorFileSystemFuture<'a, FileMetadata> {
-        Box::pin(async move {
-            let path = path.to_abs_path()?;
-            let metadata = tokio::fs::symlink_metadata(path.as_path()).await?;
-            Ok(FileMetadata {
-                is_directory: metadata.is_dir(),
-                is_file: metadata.is_file(),
-                is_symlink: metadata.file_type().is_symlink(),
-                size: metadata.len(),
-                created_at_ms: 0,
-                modified_at_ms: 0,
-            })
-        })
-    }
-
-    fn read_directory<'a>(
-        &'a self,
-        _path: &'a PathUri,
-        _sandbox: Option<&'a FileSystemSandboxContext>,
-    ) -> ExecutorFileSystemFuture<'a, Vec<ReadDirectoryEntry>> {
-        Box::pin(async move { unimplemented!("test filesystem only supports reads") })
-    }
-
-    fn walk<'a>(
-        &'a self,
-        _path: &'a PathUri,
-        _options: WalkOptions,
-        _sandbox: Option<&'a FileSystemSandboxContext>,
-    ) -> ExecutorFileSystemFuture<'a, WalkOutcome> {
-        unimplemented!()
-    }
-
-    fn remove<'a>(
-        &'a self,
-        _path: &'a PathUri,
-        _remove_options: RemoveOptions,
-        _sandbox: Option<&'a FileSystemSandboxContext>,
-    ) -> ExecutorFileSystemFuture<'a, ()> {
-        Box::pin(async move { unimplemented!("test filesystem only supports reads") })
-    }
-
-    fn copy<'a>(
-        &'a self,
-        _source_path: &'a PathUri,
-        _destination_path: &'a PathUri,
-        _copy_options: CopyOptions,
-        _sandbox: Option<&'a FileSystemSandboxContext>,
-    ) -> ExecutorFileSystemFuture<'a, ()> {
-        Box::pin(async move { unimplemented!("test filesystem only supports reads") })
-    }
-}
-
-#[tokio::test]
-async fn project_diagnostic_uses_the_current_file_and_ignores_its_provider() -> anyhow::Result<()> {
-    let dir = tempdir()?;
-    let path = dir.path().join(CONFIG_TOML_FILE);
-    let layer = ConfigLayerEntry::new(
-        ConfigLayerSource::Project {
-            dot_codex_folder: AbsolutePathBuf::from_absolute_path(dir.path())?,
-        },
-        TomlValue::Table(Default::default()),
-    );
-    std::fs::write(
-        &path,
-        "ignored_setting = true\n[tui]\nstatus_line_provider = 42\nvim_mode_default = 43\n",
-    )?;
-    let error = first_layer_config_error_from_entries(&[layer])
-        .await
-        .expect("invalid vim setting");
-    assert_eq!((error.path, error.range.start.line), (path, 4));
-    assert!(error.message.contains("43"), "{}", error.message);
-    Ok(())
-}
-
-#[tokio::test]
-async fn packaged_status_line_provider_is_ignored_but_strictly_validated() -> anyhow::Result<()> {
-    let dir = tempdir()?;
-    let path = AbsolutePathBuf::resolve_path_against_base("defaults.toml", dir.path());
-    std::fs::write(&path, "[tui]\nstatus_line_provider = 42\n")?;
-    let load = |strict_config| {
-        load_config_layers_state(
-            &TestFileSystem,
-            dir.path(),
-            /*cwd*/ None,
-            &[],
-            ConfigLoadOptions {
-                loader_overrides: LoaderOverrides {
-                    packaged_defaults_path: Some(path.clone()),
-                    ..LoaderOverrides::without_managed_config_for_tests()
-                },
-                strict_config,
-                ..Default::default()
-            },
-            &crate::NoopThreadConfigLoader,
-        )
-    };
-    let stack = load(/*strict_config*/ false).await?;
-    assert_eq!(stack.effective_config().get("tui"), None);
-    let error = load(/*strict_config*/ true)
-        .await
-        .expect_err("malformed packaged provider");
-    let diagnostic = error
-        .get_ref()
-        .and_then(|error| error.downcast_ref::<crate::ConfigLoadError>())
-        .expect("packaged config diagnostic")
-        .config_error();
-    assert_eq!(
-        (diagnostic.path.as_path(), diagnostic.range.start.line),
-        (path.as_path(), 2)
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn packaged_defaults_have_lower_precedence_than_existing_config_layers() {
-    let tmp = tempdir().expect("tempdir");
-    let packaged_defaults_path =
-        AbsolutePathBuf::resolve_path_against_base("packaged-defaults.toml", tmp.path());
-    let system_config_path = tmp.path().join("system.toml");
-    let user_config_path = tmp.path().join(CONFIG_TOML_FILE);
-
-    std::fs::write(
-        packaged_defaults_path.as_path(),
-        r#"
-model = "packaged-model"
-model_provider = "packaged-provider"
-model_context_window = 120000
-"#,
-    )
-    .expect("write packaged defaults");
-    std::fs::write(
-        &system_config_path,
-        r#"
-model = "system-model"
-model_provider = "system-provider"
-"#,
-    )
-    .expect("write system config");
-    std::fs::write(&user_config_path, r#"model = "user-model""#).expect("write user config");
-
-    let mut overrides = LoaderOverrides::without_managed_config_for_tests();
-    overrides.packaged_defaults_path = Some(packaged_defaults_path.clone());
-    overrides.system_config_path = Some(system_config_path.clone());
-
-    let stack = load_config_layers_state(
-        &TestFileSystem,
-        tmp.path(),
-        /*cwd*/ None,
-        &[(
-            "model".to_string(),
-            TomlValue::String("session-model".to_string()),
-        )],
-        overrides,
-        &crate::NoopThreadConfigLoader,
-    )
-    .await
-    .expect("load config layers");
-
-    assert_eq!(
-        stack
-            .all_layers_low_to_high()
-            .map(|layer| layer.name.clone())
-            .collect::<Vec<_>>(),
-        vec![
-            ConfigLayerSource::PackagedDefaults {
-                file: packaged_defaults_path,
-            },
-            ConfigLayerSource::System {
-                file: AbsolutePathBuf::from_absolute_path(system_config_path)
-                    .expect("absolute system config path"),
-            },
-            ConfigLayerSource::User {
-                file: AbsolutePathBuf::from_absolute_path(user_config_path)
-                    .expect("absolute user config path"),
-                profile: None,
-            },
-            ConfigLayerSource::SessionFlags,
-        ]
-    );
-    assert_eq!(
-        stack.effective_config(),
-        toml::toml! {
-            model = "session-model"
-            model_provider = "system-provider"
-            model_context_window = 120000
-        }
-        .into()
-    );
-}
-
-#[tokio::test]
-async fn ignoring_login_requirements_preserves_local_auth_backend_requirements() {
-    let tmp = tempdir().expect("tempdir");
-    let requirements_path = tmp.path().join("requirements.toml");
-    std::fs::write(
-        &requirements_path,
-        r#"allowed_login_methods = ["chatgpt"]
-allowed_chatgpt_workspaces = ["managed-workspace"]
-cli_auth_credentials_store = "keyring"
-chatgpt_base_url = "https://managed.example/backend-api/"
-"#,
-    )
-    .expect("write local authentication requirements");
-
-    let mut overrides = LoaderOverrides::without_managed_config_for_tests();
-    overrides.system_requirements_path = Some(requirements_path);
-    overrides.ignore_login_requirements = true;
-
-    let stack = load_config_layers_state(
-        &TestFileSystem,
-        tmp.path(),
-        /*cwd*/ None,
-        &[],
-        overrides,
-        &crate::NoopThreadConfigLoader,
-    )
-    .await
-    .expect("load configuration with remote login exemptions");
-
-    let requirements = stack.requirements();
-    assert_eq!(requirements.allowed_login_methods, None);
-    assert_eq!(requirements.allowed_chatgpt_workspaces, None);
-    assert_eq!(
-        requirements
-            .cli_auth_credentials_store
-            .as_ref()
-            .map(|required| required.value),
-        Some(crate::types::AuthCredentialsStoreMode::Keyring)
-    );
-    assert_eq!(
-        requirements
-            .chatgpt_base_url
-            .as_ref()
-            .map(|required| required.value.as_str()),
-        Some("https://managed.example/backend-api/")
-    );
-}
-
-#[tokio::test]
-async fn missing_packaged_defaults_file_returns_an_error() {
-    let tmp = tempdir().expect("tempdir");
-    let packaged_defaults_path =
-        AbsolutePathBuf::resolve_path_against_base("packaged-defaults.toml", tmp.path());
-    let mut overrides = LoaderOverrides::without_managed_config_for_tests();
-    overrides.packaged_defaults_path = Some(packaged_defaults_path.clone());
-
-    let err = load_config_layers_state(
-        &TestFileSystem,
-        tmp.path(),
-        /*cwd*/ None,
-        &[],
-        overrides,
-        &crate::NoopThreadConfigLoader,
-    )
-    .await
-    .expect_err("an explicitly configured packaged defaults file must exist");
-
-    assert_eq!(err.kind(), io::ErrorKind::NotFound);
-    assert_eq!(
-        err.to_string(),
-        format!(
-            "packaged defaults config file {} not found",
-            packaged_defaults_path.display()
-        )
-    );
-}
-
-#[tokio::test]
-async fn multi_agent_warns_for_explicit_user_and_project_settings() -> std::io::Result<()> {
-    let home = tempdir()?;
-    let workspace = tempdir()?;
-    let cwd = AbsolutePathBuf::try_from(workspace.path())?;
-    let trust_key = TomlValue::String(project_trust_key(workspace.path()));
-    let project_config_dir = workspace.path().join(".codex");
-    std::fs::create_dir(&project_config_dir)?;
-    let session_flags = [(
-        "features.multi_agent".to_string(),
-        TomlValue::Boolean(false),
-    )];
-    for (user, project, flags, warn) in [
-        ("", "", session_flags.as_slice(), false),
-        ("[features]\nmulti_agent = false", "", &[], true),
-        (
-            "",
-            "[features]\nmulti_agent = true",
-            session_flags.as_slice(),
-            true,
-        ),
-    ] {
-        std::fs::write(
-            home.path().join(CONFIG_TOML_FILE),
-            format!("[projects.{trust_key}]\ntrust_level = 'trusted'\n{user}"),
-        )?;
-        std::fs::write(project_config_dir.join(CONFIG_TOML_FILE), project)?;
-        let stack = load_config_layers_state(
-            &TestFileSystem,
-            home.path(),
-            Some(cwd.clone()),
-            flags,
-            LoaderOverrides::without_managed_config_for_tests(),
-            &crate::NoopThreadConfigLoader,
-        )
-        .await?;
-        let warned = stack
-            .startup_warnings()
-            .unwrap_or_default()
-            .iter()
-            .any(|warning| {
-                warning.contains(
-                    "`[features].multi_agent` is deprecated. It still controls the V1 fallback.",
-                )
-            });
-        assert_eq!(
-            (
-                stack.effective_config()["features"]["multi_agent"].as_bool(),
-                warned
-            ),
-            (Some(false), warn),
-            "user={user:?}, project={project:?}"
-        );
-    }
-    Ok(())
-}
-
-#[cfg(windows)]
-#[tokio::test]
-async fn default_windows_managed_config_is_ignored_with_warning() {
-    let tmp = tempdir().expect("tempdir");
-    let codex_home = tmp.path().join("codex-home");
-    std::fs::create_dir_all(&codex_home).expect("create codex home");
-    let managed_config_path = codex_home.join("managed_config.toml");
-    std::fs::write(
-        &managed_config_path,
-        r#"
-model = "legacy-model"
-approval_policy = "never"
-sandbox_mode = "danger-full-access"
-"#,
-    )
-    .expect("write default legacy managed config");
-    std::fs::write(codex_home.join(CONFIG_TOML_FILE), r#"model = "user-model""#)
-        .expect("write user config");
-
-    let mut overrides = LoaderOverrides::without_managed_config_for_tests();
-    overrides.managed_config_path = None;
-    overrides.system_config_path = Some(tmp.path().join("system-config.toml"));
-    overrides.system_requirements_path = Some(tmp.path().join("requirements.toml"));
-    let stack = load_config_layers_state(
-        &TestFileSystem,
-        &codex_home,
-        /*cwd*/ None,
-        &[],
-        overrides,
-        &crate::NoopThreadConfigLoader,
-    )
-    .await
-    .expect("load config layers");
-
-    assert_eq!(
-        stack.effective_config().get("model"),
-        Some(&TomlValue::String("user-model".to_string()))
-    );
-    assert_eq!(stack.requirements_toml().allowed_approval_policies, None);
-    assert_eq!(stack.requirements_toml().allowed_sandbox_modes, None);
-    assert!(stack.all_layers_low_to_high().all(|layer| !matches!(
-        &layer.name,
-        ConfigLayerSource::LegacyManagedConfigTomlFromFile { .. }
-    )));
-    let expected_warnings = vec![format!(
-        "Ignoring deprecated managed config file at {}; CODEX_HOME/managed_config.toml is no longer supported on Windows. Use %ProgramData%\\OpenAI\\Codex\\requirements.toml for enforced settings or config.toml for defaults.",
-        managed_config_path.display()
-    )];
-    assert_eq!(stack.startup_warnings(), Some(expected_warnings.as_slice()));
-}
-
-#[cfg(windows)]
-#[test]
-fn windows_local_managed_configuration_ignores_legacy_file_but_detects_requirements() {
-    let tmp = tempdir().expect("tempdir");
-    let codex_home = tmp.path().join("codex-home");
-    std::fs::create_dir_all(&codex_home).expect("create codex home");
-    std::fs::write(codex_home.join("managed_config.toml"), "")
-        .expect("write default legacy managed config");
-    let system_requirements_path = tmp.path().join("requirements.toml");
-
-    let legacy_only = has_local_managed_configuration_with_system_requirements_path(
-        &codex_home,
-        &system_requirements_path,
-    )
-    .expect("check legacy-only managed configuration");
-    std::fs::write(&system_requirements_path, "").expect("write system requirements");
-    let with_system_requirements = has_local_managed_configuration_with_system_requirements_path(
-        &codex_home,
-        &system_requirements_path,
-    )
-    .expect("check system managed configuration");
-
-    assert_eq!((legacy_only, with_system_requirements), (false, true));
-}
-
-#[tokio::test]
-async fn profile_v2_rejects_matching_legacy_profile_in_base_user_config() {
-    let tmp = tempdir().expect("tempdir");
-    let selected_config = tmp.path().join("work.config.toml");
-
-    std::fs::write(
-        tmp.path().join(CONFIG_TOML_FILE),
-        r#"
-model = "gpt-main"
-
-[profiles.work]
-model = "gpt-work"
-"#,
-    )
-    .expect("write default user config");
-    std::fs::write(&selected_config, r#"model = "gpt-work-v2""#)
-        .expect("write selected user config");
-
-    let mut overrides = LoaderOverrides::without_managed_config_for_tests();
-    overrides.user_config_path = Some(AbsolutePathBuf::resolve_path_against_base(
-        "work.config.toml",
-        tmp.path(),
-    ));
-    overrides.user_config_profile = Some("work".parse().expect("profile-v2 name"));
-
-    let err = load_config_layers_state(
-        &TestFileSystem,
-        tmp.path(),
-        /*cwd*/ None,
-        &[],
-        overrides,
-        &crate::NoopThreadConfigLoader,
-    )
-    .await
-    .expect_err("profile-v2 should reject a matching legacy profile in base user config");
-
-    assert_eq!(
-        err.kind(),
-        io::ErrorKind::InvalidData,
-        "a matching legacy profile should be a hard config error"
-    );
-    let message = err.to_string();
-    assert!(
-        message.contains("--profile `work` cannot be used"),
-        "unexpected error message: {message}"
-    );
-    assert!(
-        message.contains("config.toml"),
-        "unexpected error message: {message}"
-    );
-    assert!(
-        message.contains("[profiles.work]"),
-        "unexpected error message: {message}"
-    );
-    assert!(
-        message.contains("https://developers.openai.com/codex/config-advanced#profiles"),
-        "unexpected error message: {message}"
-    );
-}
-
-#[tokio::test]
-async fn profile_v2_rejects_matching_legacy_profile_selector_in_base_user_config() {
-    let tmp = tempdir().expect("tempdir");
-    let selected_config = tmp.path().join("work.config.toml");
-
-    std::fs::write(
-        tmp.path().join(CONFIG_TOML_FILE),
-        r#"
-profile = "work"
-model = "gpt-main"
-"#,
-    )
-    .expect("write default user config");
-    std::fs::write(&selected_config, r#"model = "gpt-work-v2""#)
-        .expect("write selected user config");
-
-    let mut overrides = LoaderOverrides::without_managed_config_for_tests();
-    overrides.user_config_path = Some(AbsolutePathBuf::resolve_path_against_base(
-        "work.config.toml",
-        tmp.path(),
-    ));
-    overrides.user_config_profile = Some("work".parse().expect("profile-v2 name"));
-
-    let err = load_config_layers_state(
-        &TestFileSystem,
-        tmp.path(),
-        /*cwd*/ None,
-        &[],
-        overrides,
-        &crate::NoopThreadConfigLoader,
-    )
-    .await
-    .expect_err("profile-v2 should reject a matching legacy profile selector");
-
-    assert_eq!(
-        err.kind(),
-        io::ErrorKind::InvalidData,
-        "a matching legacy profile selector should be a hard config error"
-    );
-    let message = err.to_string();
-    assert!(
-        message.contains("--profile `work` cannot be used"),
-        "unexpected error message: {message}"
-    );
-    assert!(
-        message.contains("profile = \"work\""),
-        "unexpected error message: {message}"
-    );
-    assert!(
-        message.contains("work.config.toml"),
-        "unexpected error message: {message}"
-    );
-}
-
-#[tokio::test]
-async fn profile_v2_allows_unrelated_legacy_profiles_in_base_user_config() {
-    let tmp = tempdir().expect("tempdir");
-    let selected_config = tmp.path().join("work.config.toml");
-
-    std::fs::write(
-        tmp.path().join(CONFIG_TOML_FILE),
-        r#"
-model = "gpt-main"
-
-[profiles.dev]
-model = "gpt-dev"
-"#,
-    )
-    .expect("write default user config");
-    std::fs::write(&selected_config, r#"model = "gpt-work-v2""#)
-        .expect("write selected user config");
-
-    let mut overrides = LoaderOverrides::without_managed_config_for_tests();
-    overrides.user_config_path = Some(AbsolutePathBuf::resolve_path_against_base(
-        "work.config.toml",
-        tmp.path(),
-    ));
-    overrides.user_config_profile = Some("work".parse().expect("profile-v2 name"));
-
-    load_config_layers_state(
-        &TestFileSystem,
-        tmp.path(),
-        /*cwd*/ None,
-        &[],
-        overrides,
-        &crate::NoopThreadConfigLoader,
-    )
-    .await
-    .expect("profile-v2 should allow unrelated legacy profiles in base user config");
-}
-
-#[test]
-fn local_layer_projection_preserves_override_blockers_and_cloud_position() {
-    let tmp = tempdir().expect("tempdir");
-    let base_dir = AbsolutePathBuf::from_absolute_path(tmp.path()).expect("absolute base");
-    let layer = |source, contents| LocalTomlLayer {
-        source,
-        base_dir: base_dir.clone(),
-        toml: toml::from_str(contents).expect("valid TOML"),
-    };
-    let layers = LocalConfigLayers {
-        config: LocalTomlLayerStack {
-            layers: vec![
-                layer(
-                    ConfigLayerSource::System {
-                        file: base_dir.join("system.toml"),
-                    },
-                    r#"ignored=true
-                    "literal.key"="literal"
-                    array=[1,2]
-                    [a]
-                    b=1
-                    c=2
-                    "#,
-                ),
-                layer(
-                    ConfigLayerSource::SessionFlags,
-                    "a=2\nignored=false\nonly_user=true",
-                ),
-                layer(
-                    ConfigLayerSource::LegacyManagedConfigTomlFromMdm,
-                    "[a]\nunrequested=true",
-                ),
-            ],
-            cloud_insertion_index: 1,
-        },
-        requirements: LocalTomlLayerStack {
-            layers: Vec::<LocalTomlLayer<RequirementSource>>::new(),
-            cloud_insertion_index: 0,
-        },
-    };
-
-    let only_user = layers.clone().project(&[vec!["only_user".into()]], &[]);
-    assert_eq!(only_user.config.layers.len(), 1);
-    assert_eq!(only_user.config.cloud_insertion_index, 0);
-
-    let projected = layers.project(
-        &[
-            vec!["a".into(), "b".into()],
-            vec!["array".into(), "unused".into()],
-            vec!["literal.key".into()],
-        ],
-        &[],
-    );
-
-    assert_eq!(
-        projected.config,
-        LocalTomlLayerStack {
-            layers: vec![
-                layer(
-                    ConfigLayerSource::System {
-                        file: base_dir.join("system.toml"),
-                    },
-                    r#""literal.key"="literal"
-                    array=[1,2]
-                    [a]
-                    b=1"#,
-                ),
-                layer(ConfigLayerSource::SessionFlags, "a=2"),
-                layer(ConfigLayerSource::LegacyManagedConfigTomlFromMdm, "[a]"),
-            ],
-            cloud_insertion_index: 1,
-        }
-    );
-
-    let mut merged = TomlValue::Table(toml::map::Map::new());
-    for layer in projected.config.layers {
-        merge_toml_values(&mut merged, &layer.toml);
-    }
-    assert_eq!(
-        merged.get("a"),
-        Some(&TomlValue::Table(toml::map::Map::new()))
-    );
-}
-
-#[tokio::test]
-async fn local_layers_keep_raw_paths_order_and_legacy_requirements() {
-    let tmp = tempdir().expect("tempdir");
-    let codex_home = tmp.path().join("codex-home");
-    let project = tmp.path().join("project");
-    let dot_codex = project.join(".codex");
-    let system_dir = tmp.path().join("system");
-    let managed_dir = tmp.path().join("managed");
-    for dir in [&codex_home, &dot_codex, &system_dir, &managed_dir] {
-        std::fs::create_dir_all(dir).expect("create fixture directory");
-    }
-    std::fs::write(project.join(".project-root"), "").expect("write project marker");
-
-    let project_key = project_trust_key(&project);
-    let project_key = TomlValue::String(project_key).to_string();
-    let user_config = |trust_level| {
-        format!(
-            "project_root_markers=[\".project-root\"]\nmodel_instructions_file=\"./user.md\"\n[projects.{project_key}]\ntrust_level=\"{trust_level}\""
-        )
-    };
-    let user_file = codex_home.join(CONFIG_TOML_FILE);
-    std::fs::write(
-        &user_file,
-        format!(
-            "{}\n[features.network_proxy]\nenabled=true\ncredential_broker=true\n",
-            user_config("trusted")
-        ),
-    )
-    .expect("write user config");
-    let system_file = system_dir.join(CONFIG_TOML_FILE);
-    std::fs::write(&system_file, "model_instructions_file = \"./system.md\"")
-        .expect("write system config");
-    std::fs::write(
-        dot_codex.join(CONFIG_TOML_FILE),
-        "model_instructions_file = \"./project.md\"\nopenai_base_url = \"https://ignored\"",
-    )
-    .expect("write project config");
-    let managed_file = managed_dir.join("managed_config.toml");
-    std::fs::write(
-        &managed_file,
-        "approval_policy = \"never\"\nsandbox_mode = \"workspace-write\"\nmodel_instructions_file = \"./managed.md\"",
-    )
-    .expect("write legacy managed config");
-    let requirements_file = managed_dir.join("requirements.toml");
-    std::fs::write(
-        &requirements_file,
-        "allowed_sandbox_modes = [\"future-mode\"]\nlog_dir = \"./logs\"",
-    )
-    .expect("write system requirements");
-
-    let mut overrides = LoaderOverrides::with_managed_config_path_for_tests(managed_file.clone());
-    overrides.system_config_path = Some(system_file.clone());
-    overrides.system_requirements_path = Some(requirements_file.clone());
-    let cwd = AbsolutePathBuf::from_absolute_path(&project).expect("absolute cwd");
-    let layers = local::load_local_config_layers_with_overrides(
-        &TestFileSystem,
-        &codex_home,
-        &cwd,
-        &overrides,
-    )
-    .await
-    .expect("load local layers");
-
-    assert_eq!(
-        layers
-            .config
-            .layers
-            .iter()
-            .map(|layer| layer.base_dir.to_path_buf())
-            .collect::<Vec<_>>(),
-        vec![
-            system_dir.clone(),
-            codex_home.clone(),
-            dot_codex.clone(),
-            managed_dir.clone(),
-        ]
-    );
-    assert_eq!(layers.config.cloud_insertion_index, 1);
-    assert_eq!(layers.requirements.cloud_insertion_index, 1);
-    assert_eq!(
-        (
-            layers.config.layers[2].toml.clone(),
-            layers.config.layers[3]
-                .toml
-                .get("model_instructions_file")
-                .cloned(),
-            layers.requirements.layers[0]
-                .toml
-                .get("log_dir")
-                .cloned(),
-            layers.requirements.layers[1].toml.clone(),
-        ),
-        (
-            toml::from_str("model_instructions_file = \"./project.md\"")
-                .expect("project TOML"),
-            Some(TomlValue::String("./managed.md".into())),
-            Some(TomlValue::String("./logs".into())),
-            toml::from_str(
-                "allowed_approval_policies=[\"never\"]\nallowed_sandbox_modes=[\"read-only\",\"workspace-write\"]"
-            )
-            .expect("legacy requirements TOML"),
-        )
-    );
-
-    {
-        std::fs::write(
-            &system_file,
-            "model_instructions_file='./system.md'\n\
-             [shell_environment_policy.set]\nGH_HOST='github.stale.example'\n\
-             GH_ENTERPRISE_TOKEN='ghp_stale'\n",
-        )
-        .expect("write stale system GitHub host");
-        std::fs::write(
-            &user_file,
-            format!(
-                "{}\n[features.network_proxy]\nenabled=true\ncredential_broker=true\n\
-                 [shell_environment_policy.set]\ngh_host='github.trusted.example'\n\
-                 gh_enterprise_token='ghp_trusted'\nOPENAI_BASE_URL=''\n",
-                user_config("trusted")
-            ),
-        )
-        .expect("write lowercase trusted GitHub host");
-        std::fs::write(
-            dot_codex.join(CONFIG_TOML_FILE),
-            "[shell_environment_policy]\ninherit='none'\n",
-        )
-        .expect("write project environment policy");
-        let layers = local::load_local_config_layers_with_overrides(
-            &TestFileSystem,
-            &codex_home,
-            &cwd,
-            &overrides,
-        )
-        .await
-        .expect("load lowercase trusted GitHub host");
-        assert_eq!(
-            layers.config.layers[2].toml,
-            toml::from_str::<TomlValue>("[shell_environment_policy]\ninherit='none'")
-                .expect("project policy")
-        );
-    }
-
-    std::fs::write(&user_file, user_config("untrusted")).expect("write user config");
-    let layers = local::load_local_config_layers_with_overrides(
-        &TestFileSystem,
-        &codex_home,
-        &cwd,
-        &overrides,
-    )
-    .await
-    .expect("load local layers");
-    assert_eq!(
-        layers
-            .config
-            .layers
-            .iter()
-            .filter(|layer| matches!(layer.source, ConfigLayerSource::Project { .. }))
-            .count(),
-        0
-    );
-}
-
-#[test]
-fn project_config_cannot_override_guardian_v3_prompts_limits_or_shadow_toggle() {
-    let mut project: TomlValue = toml::toml! {
-        [features.guardianv3]
-        max_instruction_tokens = 1
-        shadow_board_limit_mib = 512
-        shadow_enabled = true
-        [features.guardianv3.housekeeper]
-        routing_instructions = "Use project routing"
-        batch_timeout_ms = 15000
-        [features.guardianv3.reviewer]
-        retrieval_instructions = "Use project retrieval"
-    }
-    .into();
-    let mut user: TomlValue = toml::toml! {
-        [features.guardianv3]
-        max_instruction_tokens = 200
-        [features.guardianv3.housekeeper]
-        routing_instructions = "Use my routing"
-    }
-    .into();
-
-    let ignored = sanitize_project_config(
-        &mut project,
-        CredentialBrokerProjectState::Unconfigured,
-        &[],
-    );
-    merge_toml_values(&mut user, &project);
-
-    assert_eq!(
-        ignored,
-        [
-            "features.guardianv3.max_instruction_tokens",
-            "features.guardianv3.shadow_board_limit_mib",
-            "features.guardianv3.shadow_enabled",
-            "features.guardianv3.housekeeper.routing_instructions",
-            "features.guardianv3.reviewer.retrieval_instructions",
-        ]
-    );
-    assert_eq!(
-        user,
-        toml::toml! {
-            [features.guardianv3]
-            max_instruction_tokens = 200
-            [features.guardianv3.housekeeper]
-            routing_instructions = "Use my routing"
-            batch_timeout_ms = 15000
-            [features.guardianv3.reviewer]
-        }
-        .into()
-    );
-}
-
-#[test]
-fn project_config_ignores_positional_guardian_v3_settings() {
-    let mut project: TomlValue =
-        toml::from_str("features.guardianv3 = [512, true, true, true, {}, {}, 1]").unwrap();
-    let sanitize = |project: &mut TomlValue| {
-        sanitize_project_config(project, CredentialBrokerProjectState::Unconfigured, &[])
-    };
-    assert_eq!(sanitize(&mut project), ["features.guardianv3"]);
-    assert!(project["features"].get("guardianv3").is_none());
-
-    let mut project: TomlValue = toml::toml! {
-        [features.guardianv3]
-        enabled = true
-        housekeeper = ["Use project routing", 15000]
-        reviewer = ["Use project retrieval"]
-    }
-    .into();
-    assert_eq!(
-        sanitize(&mut project),
-        [
-            "features.guardianv3.housekeeper",
-            "features.guardianv3.reviewer"
-        ]
-    );
-    assert_eq!(
-        project,
-        toml::toml! { [features.guardianv3] enabled = true }.into()
-    );
-}
-
-#[test]
-fn project_config_cannot_change_protected_features() {
-    for key in [
-        "respect_system_proxy",
-        "system_proxy_fallback",
-        "credential_masking",
-        "guardianv3.shadow_enabled",
-    ] {
-        for enabled in [false, true] {
-            let mut config: TomlValue =
-                toml::from_str(&format!("[features]\n'{key}' = {enabled}\nplugins = true"))
-                    .expect("valid project config");
-            let ignored = sanitize_project_config(
-                &mut config,
-                CredentialBrokerProjectState::Unconfigured,
-                &[],
-            );
-            assert_eq!(ignored, vec![format!("features.{key}")]);
-            assert_eq!(
-                config,
-                toml::from_str::<TomlValue>("[features]\nplugins = true")
-                    .expect("valid expected config"),
-            );
-        }
-    }
-}
-
-#[test]
-fn otel_headers_helpers_cannot_come_from_repository_config() {
-    let mut config: TomlValue = toml::from_str(
-        "[otel]\nheaders_helper = 'untrusted-command'\nheaders_helper_refresh_interval_ms = 1",
-    )
-    .unwrap();
-    let ignored =
-        sanitize_project_config(&mut config, CredentialBrokerProjectState::Unconfigured, &[]);
-    assert_eq!(ignored, ["otel"]);
-    assert!(config.get("otel").is_none());
-}
-
-#[test]
-fn otel_headers_helper_interval_must_be_positive() {
-    assert!(
-        toml::from_str::<ConfigToml>(
-            "[otel]\nheaders_helper = 'helper'\nheaders_helper_refresh_interval_ms = 0"
-        )
-        .is_err()
-    );
-    let config: ConfigToml = toml::from_str(
-        "[otel]\nheaders_helper = 'helper'\nheaders_helper_refresh_interval_ms = 900000",
-    )
-    .unwrap();
-    let otel = config.otel.unwrap();
-    assert_eq!(otel.headers_helper.as_deref(), Some("helper"));
-    assert_eq!(
-        otel.headers_helper_refresh_interval_ms.unwrap().get(),
-        900000
-    );
-}
-
-#[tokio::test]
-async fn guardian_refresh_validates_fallback_after_merging_retained_layers() {
-    let mut stack = ConfigLayerStack::new(
-        vec![
-            ConfigLayerEntry::new(
-                ConfigLayerSource::EnterpriseManaged {
-                    id: "workspace".into(),
-                    name: "Workspace".into(),
-                },
-                toml::from_str("[auto_review]\npolicy = 'old policy'").unwrap(),
-            ),
-            ConfigLayerEntry::new(
-                ConfigLayerSource::SessionFlags,
-                toml::from_str("model = 'session-model'").unwrap(),
-            ),
-        ],
-        ConfigRequirements {
-            allow_login_shell: Some(crate::Sourced::new(
-                /*value*/ false,
-                RequirementSource::Unknown,
-            )),
-            ..Default::default()
-        },
-        ConfigRequirementsToml {
-            allow_login_shell: Some(false),
-            ..Default::default()
-        },
-    )
-    .unwrap();
-    let home = tempdir().unwrap();
-    let path = home.path().join("managed.toml");
-    std::fs::write(&path, "sandbox_mode = 'invalid'").unwrap();
-    let overrides = LoaderOverrides::with_managed_config_path_for_tests(path);
-    let load = |cloud_config_bundle, revision| {
-        load_guardian_policy_snapshot(
-            &TestFileSystem,
-            home.path(),
-            &overrides,
-            cloud_config_bundle,
-            revision,
-        )
-    };
-    let bundle =
-        crate::test_support::CloudConfigBundleFixture::enterprise_config("model = 'irrelevant'")
-            .add_enterprise_config("auto_review = 1")
-            .add_enterprise_config("auto_review.policy = 'lower priority'")
-            .add_enterprise_requirement("allowed_approvals_reviewers = ['auto_review']")
-            .into_loader();
-    let snapshot = load(&bundle, /*revision*/ 1).await.unwrap();
-    let before = stack.effective_config();
-    let mut retained = stack.clone();
-    stack.apply_guardian_policy(&snapshot);
-    retained.retain_guardian_policy_from(&stack);
-    assert_eq!(retained, stack);
-    assert!(
-        stack
-            .requirements()
-            .approvals_reviewer
-            .can_set(&codex_protocol::config_types::ApprovalsReviewer::User)
-            .is_err()
-    );
-    assert_eq!(stack.effective_config(), before);
-    assert_eq!(
-        stack.requirements().allow_login_shell,
-        Some(crate::Sourced::new(
-            /*value*/ false,
-            RequirementSource::Unknown
-        ))
-    );
-    assert!(stack.guardian_config().is_err());
-
-    let local = stack
-        .clone()
-        .with_session_config(toml::from_str("auto_review.policy = 'local'").unwrap())
-        .unwrap();
-    assert_eq!(
-        local.guardian_config().unwrap(),
-        crate::config_toml::AutoReviewToml {
-            policy: Some("local".to_owned()),
-            ..Default::default()
-        }
-    );
-    // Removing the workspace bundle must not revive its old managed fallback.
-    let removed = load(
-        &crate::CloudConfigBundleLoader::default(),
-        snapshot.revision + 1,
-    )
-    .await
-    .unwrap();
-    stack.apply_guardian_policy(&removed);
-    assert_eq!(
-        stack.guardian_config().unwrap(),
-        crate::config_toml::AutoReviewToml::default()
-    );
-}
```

### codex-rs/config/src/types.rs — apps, tui-fields

```diff
--- rust-v0.174.0/codex-rs/config/src/types.rs
+++ rust-v0.175.0/codex-rs/config/src/types.rs
@@ -77,6 +77,7 @@
     pub provider: codex_model_provider_info::ModelProviderInfo,
     pub http_client_factory: codex_http_client::HttpClientFactory,
     pub gif_enabled: bool,
+    pub per_environment_context: bool,
     pub deferred: bool,
 }
 
@@ -929,6 +930,19 @@
     Default,
 }
 
+fn deserialize_max_conversation_width<'de, D>(deserializer: D) -> Result<Option<u16>, D::Error>
+where
+    D: serde::Deserializer<'de>,
+{
+    let width = Option::<u16>::deserialize(deserializer)?;
+    if width.is_some_and(|width| width < 20) {
+        return Err(serde::de::Error::custom(
+            "tui.max_conversation_width must be at least 20 columns",
+        ));
+    }
+    Ok(width)
+}
+
 /// Collection of settings that are specific to the TUI.
 #[derive(Serialize, Deserialize, Debug, Clone, PartialEq, Default, JsonSchema)]
 #[schemars(deny_unknown_fields)]
@@ -1005,6 +1019,12 @@
     /// Summarize tool calls and collapse completed turns in the full-screen transcript. Defaults to `true`.
     #[serde(default = "default_true")]
     pub collapse_turn_details: bool,
+
+    /// Maximum width of the conversation and prompt box, in terminal columns.
+    /// Unset uses the available width. Raw inline scrollback keeps native terminal wrapping.
+    #[serde(default, deserialize_with = "deserialize_max_conversation_width")]
+    #[schemars(range(min = 20, max = 65535))]
+    pub max_conversation_width: Option<u16>,
 
     /// Preferred docked sidebar width as a percentage of the terminal. Defaults to one third.
     #[serde(default)]
```

### codex-rs/core/config.schema.json — schema

```diff
--- rust-v0.174.0/codex-rs/core/config.schema.json
+++ rust-v0.175.0/codex-rs/core/config.schema.json
@@ -260,7 +260,7 @@
       "type": "object"
     },
     "ApprovalsReviewer": {
-      "description": "Configures who approval requests are routed to for review. Examples include sandbox escapes, blocked network access, MCP approval prompts, and ARC escalations. Defaults to `user`. `auto_review` uses a carefully prompted subagent to gather relevant context and apply a risk-based decision framework before approving or denying the request. The legacy value `guardian_subagent` is accepted for compatibility.",
+      "description": "Configures who approval requests are routed to for review. Examples include sandbox escapes, blocked network access, MCP approval prompts, and ARC escalations. Eligible OpenAI sessions default to `auto_review`. `user` requests manual review. `auto_review` uses a carefully prompted subagent to gather relevant context and apply a risk-based decision framework before approving or denying the request. The legacy value `guardian_subagent` is accepted for compatibility.",
       "enum": [
         "user",
         "auto_review",
@@ -1222,6 +1222,9 @@
             "mcp_oauth_refresh_coordination": {
               "type": "boolean"
             },
+            "mcp_refresh_reason_telemetry": {
+              "type": "boolean"
+            },
             "mcp_shared_repl_cwd": {
               "type": "boolean"
             },
@@ -1280,6 +1283,12 @@
               "type": "boolean"
             },
             "personality": {
+              "type": "boolean"
+            },
+            "pets": {
+              "type": "boolean"
+            },
+            "pets_creation": {
               "type": "boolean"
             },
             "plugin_discovery_prefetch": {
@@ -2361,7 +2370,7 @@
       "description": "User-configurable prompt, approval, and context settings for Guardian v2.",
       "properties": {
         "async_classifier_conversation_token_limit": {
-          "description": "Reset retained async history when the next request exceeds this token estimate. Defaults to 100,000. Fresh requests remain subject to the model's input limit.",
+          "description": "Soft reset limit for retained async history. Defaults to 100,000 tokens. If a fresh review reaches this limit, projected input may grow up to 20,000 tokens beyond that review's reported usage. Even a limit of 1 can allow reuse. The model's input limit still applies.",
           "format": "uint",
           "minimum": 1.0,
           "type": "integer"
@@ -3569,6 +3578,10 @@
           "description": "Whether this provider supports the Responses API WebSocket transport.",
           "type": "boolean"
         },
+        "usage_url": {
+          "description": "Full URL of the provider's current-user spend endpoint (typically /v1/usage/me). Only configure a trusted endpoint. Reads use the provider's credentials. When omitted, account/rateLimits/read keeps its existing account backend.",
+          "type": "string"
+        },
         "websocket_connect_timeout_ms": {
           "description": "Maximum time (in milliseconds) to wait for a websocket connection attempt before treating it as failed.",
           "format": "uint64",
@@ -3597,7 +3610,7 @@
           "type": "integer"
         },
         "disable_direct_message": {
-          "description": "Disable the model's direct-message tools; spawning and automatic child results remain available.",
+          "description": "Disable V2 direct-message tools while retaining automatic child results. V3 workers use `send_message` to report results, so V3 always includes it in the native tool set.",
           "type": "boolean"
         },
         "disable_native_tools": {
@@ -5879,6 +5892,14 @@
             }
           },
           "description": "Keybinding overrides for the TUI.\n\nThis supports rebinding selected actions globally and by context. Context bindings take precedence over `global` bindings."
+        },
+        "max_conversation_width": {
+          "default": null,
+          "description": "Maximum width of the conversation and prompt box, in terminal columns. Unset uses the available width. Raw inline scrollback keeps native terminal wrapping.",
+          "format": "uint16",
+          "maximum": 65535.0,
+          "minimum": 20.0,
+          "type": "integer"
         },
         "model_availability_nux": {
           "allOf": [
@@ -8700,6 +8721,9 @@
         "mcp_oauth_refresh_coordination": {
           "type": "boolean"
         },
+        "mcp_refresh_reason_telemetry": {
+          "type": "boolean"
+        },
         "mcp_shared_repl_cwd": {
           "type": "boolean"
         },
@@ -8758,6 +8782,12 @@
           "type": "boolean"
         },
         "personality": {
+          "type": "boolean"
+        },
+        "pets": {
+          "type": "boolean"
+        },
+        "pets_creation": {
           "type": "boolean"
         },
         "plugin_discovery_prefetch": {
```

### codex-rs/core/src/config/config_tests.rs — explicit-workspace, web-search-full-test, web-search-restriction

```diff
--- rust-v0.174.0/codex-rs/core/src/config/config_tests.rs
+++ rust-v0.175.0/codex-rs/core/src/config/config_tests.rs
@@ -1,14621 +0,0 @@
-use crate::config::edit::ConfigEdit;
-use crate::config::edit::ConfigEditsBuilder;
-use crate::config::edit::apply_blocking;
-use crate::context::ContextualUserFragment;
-use crate::plugins::plugins_manager_for_config;
-use crate::session::multi_agents::resolve_usage_hints;
-use assert_matches::assert_matches;
-use codex_config::CONFIG_TOML_FILE;
-use codex_config::ConfigLayerEntry;
-use codex_config::ConfigLayerSource;
-use codex_config::ConfigLayerStack;
-use codex_config::McpServerCommandMatcher;
-use codex_config::McpServerDisabledReason;
-use codex_config::McpServerIdentity;
-use codex_config::McpServerRequirement;
-use codex_config::McpServerValueMatcher;
-use codex_config::ProfileV2Name;
-use codex_config::RequirementSource;
-use codex_config::Sourced;
-use codex_config::config_toml::AgentRoleToml;
-use codex_config::config_toml::AgentsToml;
-use codex_config::config_toml::AutoReviewToml;
-use codex_config::config_toml::ConfigToml;
-use codex_config::config_toml::ExperimentalRequestUserInput;
-use codex_config::config_toml::ProjectConfig;
-use codex_config::config_toml::RealtimeConfig;
-use codex_config::config_toml::RealtimeToml;
-use codex_config::config_toml::RealtimeTransport;
-use codex_config::config_toml::RealtimeWsMode;
-use codex_config::config_toml::RealtimeWsVersion;
-use codex_config::config_toml::ToolsToml;
-use codex_config::loader::project_trust_key;
-use codex_config::permissions_toml::FilesystemPermissionToml;
-use codex_config::permissions_toml::FilesystemPermissionsToml;
-use codex_config::permissions_toml::NetworkDomainPermissionToml;
-use codex_config::permissions_toml::NetworkDomainPermissionsToml;
-use codex_config::permissions_toml::NetworkMitmActionToml;
-use codex_config::permissions_toml::NetworkMitmHookToml;
-use codex_config::permissions_toml::NetworkMitmToml;
-use codex_config::permissions_toml::NetworkToml;
-use codex_config::permissions_toml::PermissionProfileToml;
-use codex_config::permissions_toml::PermissionsToml;
-use codex_config::permissions_toml::WorkspaceRootsToml;
-use codex_config::types::AppToolApproval;
-use codex_config::types::ApprovalsReviewer;
-use codex_config::types::BundledSkillsConfig;
-use codex_config::types::FeedbackConfigToml;
-use codex_config::types::HistoryPersistence;
-use codex_config::types::McpServerEnvVar;
-use codex_config::types::McpServerOAuthConfig;
-use codex_config::types::McpServerToolConfig;
-use codex_config::types::McpServerTransportConfig;
-use codex_config::types::MemoriesConfig;
-use codex_config::types::MemoriesToml;
-use codex_config::types::ModelAvailabilityNuxConfig;
-use codex_config::types::Notice;
-use codex_config::types::NotificationCondition;
-use codex_config::types::NotificationMethod;
-use codex_config::types::Notifications;
-use codex_config::types::OtelConfigToml;
-use codex_config::types::OtelExporterKind;
-use codex_config::types::ResumeCwdMode;
-use codex_config::types::SandboxWorkspaceWrite;
-use codex_config::types::SessionPickerViewMode;
-use codex_config::types::SkillsConfig;
-use codex_config::types::ToolSuggestDisabledTool;
-use codex_config::types::ToolSuggestDiscoverableType;
-use codex_config::types::Tui;
-use codex_config::types::TuiKeymap;
-use codex_config::types::TuiNotificationSettings;
-use codex_config::types::TuiPetAnchor;
-use codex_config::types::WindowsSandboxModeToml;
-use codex_config::types::WindowsToml;
-use codex_exec_server::LOCAL_FS;
-use codex_features::Feature;
-use codex_features::FeaturesToml;
-use codex_login::CodexAuth;
-use codex_login::default_client::RESIDENCY_HEADER_NAME;
-use codex_login::test_support::auth_manager_from_optional_auth;
-use codex_model_provider::ProviderCapabilities;
-use codex_model_provider_info::LMSTUDIO_OSS_PROVIDER_ID;
-use codex_model_provider_info::OLLAMA_OSS_PROVIDER_ID;
-use codex_model_provider_info::WireApi;
-use codex_models_manager::bundled_models_response;
-use codex_network_proxy::NetworkMode;
-use codex_prompts::ResolvedMessage;
-use codex_protocol::config_types::ModelProviderAuthInfo;
-use codex_protocol::config_types::SERVICE_TIER_DEFAULT_REQUEST_VALUE;
-use codex_protocol::config_types::ServiceTier;
-use codex_protocol::models::ActivePermissionProfile;
-use codex_protocol::models::BUILT_IN_PERMISSION_PROFILE_DANGER_FULL_ACCESS;
-use codex_protocol::models::BUILT_IN_PERMISSION_PROFILE_READ_ONLY;
-use codex_protocol::models::BUILT_IN_PERMISSION_PROFILE_WORKSPACE;
-use codex_protocol::models::ManagedFileSystemPermissions;
-use codex_protocol::models::PermissionProfile;
-use codex_protocol::models::SandboxEnforcement;
-use codex_protocol::permissions::FileSystemAccessMode;
-use codex_protocol::permissions::FileSystemPath;
-use codex_protocol::permissions::FileSystemSandboxEntry;
-use codex_protocol::permissions::FileSystemSandboxPolicy;
-use codex_protocol::permissions::FileSystemSpecialPath;
-use codex_protocol::permissions::NetworkSandboxPolicy;
-use codex_protocol::permissions::ReadDenyMatcher;
-use codex_protocol::protocol::MultiAgentVersion;
-use codex_protocol::protocol::SandboxPolicy;
-use codex_protocol_test_support::ContentItemTestExt;
-use codex_utils_path_uri::LegacyAppPathString;
-use serde::Deserialize;
-use tempfile::tempdir;
-
-use super::*;
-use core_test_support::PathBufExt;
-use core_test_support::PathExt;
-use core_test_support::TempDirExt;
-use core_test_support::test_absolute_path;
-use indexmap::IndexMap;
-use pretty_assertions::assert_eq;
-use rmcp::model::ElicitationCapability;
-use rmcp::model::FormElicitationCapability;
-use rmcp::model::UrlElicitationCapability;
-
-use codex_config::test_support::CloudConfigBundleFixture;
-use std::collections::BTreeMap;
-use std::collections::HashMap;
-use std::path::Path;
-use std::time::Duration;
-use tempfile::TempDir;
-
-fn stdio_mcp(command: &str) -> McpServerConfig {
-    stdio_mcp_with_args(command, &[])
-}
-
-fn stdio_mcp_with_args(command: &str, args: &[&str]) -> McpServerConfig {
-    McpServerConfig {
-        auth: Default::default(),
-        transport: McpServerTransportConfig::Stdio {
-            command: command.to_string(),
-            args: args.iter().map(ToString::to_string).collect(),
-            env: None,
-            env_vars: Vec::new(),
-            cwd: None,
-        },
-        environment_id: codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID.to_string(),
-        enabled: true,
-        required: false,
-        startup_readiness: Default::default(),
-        supports_parallel_tool_calls: false,
-        tool_input_schema_max_bytes: None,
-        omit_tools_from: None,
-        disabled_reason: None,
-        startup_timeout_sec: None,
-        tool_timeout_sec: None,
-        default_tools_approval_mode: None,
-        enabled_tools: None,
-        disabled_tools: None,
-        scopes: None,
-        oauth: None,
-        oauth_resource: None,
-        tools: HashMap::new(),
-    }
-}
-
-fn http_mcp(url: &str) -> McpServerConfig {
-    McpServerConfig {
-        auth: Default::default(),
-        transport: McpServerTransportConfig::StreamableHttp {
-            url: url.to_string(),
-            bearer_token_env_var: None,
-            http_headers: None,
-            env_http_headers: None,
-            http_headers_helper: None,
-            http_headers_helper_env_vars: None,
-        },
-        environment_id: codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID.to_string(),
-        enabled: true,
-        required: false,
-        startup_readiness: Default::default(),
-        supports_parallel_tool_calls: false,
-        tool_input_schema_max_bytes: None,
-        omit_tools_from: None,
-        disabled_reason: None,
-        startup_timeout_sec: None,
-        tool_timeout_sec: None,
-        default_tools_approval_mode: None,
-        enabled_tools: None,
-        disabled_tools: None,
-        scopes: None,
-        oauth: None,
-        oauth_resource: None,
-        tools: HashMap::new(),
-    }
-}
-
-async fn derive_legacy_sandbox_policy_for_test(
-    cfg: &ConfigToml,
-    sandbox_mode_override: Option<SandboxMode>,
-    windows_sandbox_level: WindowsSandboxLevel,
-    active_project: Option<&ProjectConfig>,
-    permission_profile_constraint: Option<&Constrained<PermissionProfile>>,
-) -> SandboxPolicy {
-    let permission_profile = cfg
-        .derive_permission_profile(
-            sandbox_mode_override,
-            windows_sandbox_level,
-            active_project,
-            permission_profile_constraint,
-        )
-        .await;
-    permission_profile
-        .to_legacy_sandbox_policy(Path::new("/"))
-        .unwrap_or_else(|err| {
-            tracing::warn!(
-                error = %err,
-                "derived permission profile cannot be represented as a legacy sandbox policy; falling back to read-only"
-            );
-            SandboxPolicy::new_read_only_policy()
-        })
-}
-
-#[tokio::test]
-async fn load_config_normalizes_relative_cwd_override() -> std::io::Result<()> {
-    let expected_cwd = AbsolutePathBuf::relative_to_current_dir("nested")?;
-    let codex_home = tempdir()?;
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        ConfigOverrides {
-            cwd: Some(PathBuf::from("nested")),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(config.cwd, expected_cwd);
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_applies_optional_mcp_startup_grace() -> std::io::Result<()> {
-    let codex_home = tempdir()?;
-    let config_toml: ConfigToml = toml::from_str("mcp_optional_startup_grace_ms = 2500")
-        .expect("optional MCP startup grace should parse from config.toml");
-    let config = Config::load_from_base_config_with_overrides(
-        config_toml,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.mcp_optional_startup_grace,
-        Duration::from_millis(2500)
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_resolves_thread_unload_delay() -> anyhow::Result<()> {
-    let codex_home = tempdir()?;
-    for (toml, seconds) in [
-        ("", 60),
-        ("thread_unload_delay_secs = 0", 0),
-        ("thread_unload_delay_secs = 1800", 1800),
-    ] {
-        let config = Config::load_from_base_config_with_overrides(
-            toml::from_str(toml)?,
-            ConfigOverrides::default(),
-            codex_home.abs(),
-        )
-        .await?;
-        assert_eq!(config.thread_unload_delay, Duration::from_secs(seconds));
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_rejects_thread_unload_delay_overflow() -> anyhow::Result<()> {
-    let codex_home = tempdir()?;
-    let error = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            thread_unload_delay_secs: Some(u64::MAX),
-            ..Default::default()
-        },
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await
-    .expect_err("idle timeout must fit in a monotonic deadline");
-    assert_eq!(error.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(error.to_string(), "thread_unload_delay_secs is too large");
-    Ok(())
-}
-
-#[tokio::test]
-async fn test_toml_parsing() {
-    let history_with_persistence = r#"
-[history]
-persistence = "save-all"
-"#;
-    let history_with_persistence_cfg = toml::from_str::<ConfigToml>(history_with_persistence)
-        .expect("TOML deserialization should succeed");
-    assert_eq!(
-        Some(History {
-            persistence: HistoryPersistence::SaveAll,
-            max_bytes: None,
-        }),
-        history_with_persistence_cfg.history
-    );
-
-    let history_no_persistence = r#"
-[history]
-persistence = "none"
-"#;
-
-    let history_no_persistence_cfg = toml::from_str::<ConfigToml>(history_no_persistence)
-        .expect("TOML deserialization should succeed");
-    assert_eq!(
-        Some(History {
-            persistence: HistoryPersistence::None,
-            max_bytes: None,
-        }),
-        history_no_persistence_cfg.history
-    );
-
-    let memories = r#"
-[memories]
-disable_on_external_context = true
-generate_memories = false
-use_memories = false
-dedicated_tools = true
-max_raw_memories_for_consolidation = 512
-max_unused_days = 21
-max_rollout_age_days = 42
-max_rollouts_per_startup = 9
-min_rollout_idle_hours = 24
-min_rate_limit_remaining_percent = 12
-extract_model = "gpt-5-mini"
-consolidation_model = "gpt-5.2"
-consolidation_service_tier = "fast"
-"#;
-    let memories_cfg =
-        toml::from_str::<ConfigToml>(memories).expect("TOML deserialization should succeed");
-    assert_eq!(
-        Some(MemoriesToml {
-            dual_write: None,
-            version: None,
-            disable_on_external_context: Some(true),
-            generate_memories: Some(false),
-            use_memories: Some(false),
-            dedicated_tools: Some(true),
-            max_raw_memories_for_consolidation: Some(512),
-            max_unused_days: Some(21),
-            max_rollout_age_days: Some(42),
-            max_rollouts_per_startup: Some(9),
-            min_rollout_idle_hours: Some(24),
-            min_rate_limit_remaining_percent: Some(12),
-            extract_model: Some("gpt-5-mini".to_string()),
-            consolidation_model: Some("gpt-5.2".to_string()),
-            consolidation_service_tier: Some("fast".to_string()),
-        }),
-        memories_cfg.memories
-    );
-
-    let config = Config::load_from_base_config_with_overrides(
-        memories_cfg,
-        ConfigOverrides::default(),
-        tempdir().expect("tempdir").abs(),
-    )
-    .await
-    .expect("load config from memories settings");
-    assert_eq!(
-        config.memories,
-        MemoriesConfig {
-            dual_write: false,
-            version: codex_protocol::MemoryVersion::V1,
-            disable_on_external_context: true,
-            generate_memories: false,
-            use_memories: false,
-            dedicated_tools: true,
-            max_raw_memories_for_consolidation: 512,
-            max_unused_days: 21,
-            max_rollout_age_days: 42,
-            max_rollouts_per_startup: 9,
-            min_rollout_idle_hours: 24,
-            min_rate_limit_remaining_percent: 12,
-            extract_model: Some("gpt-5-mini".to_string()),
-            consolidation_model: Some("gpt-5.2".to_string()),
-            consolidation_service_tier: "priority".to_string(),
-        }
-    );
-
-    let legacy_memories_cfg =
-        toml::from_str::<ConfigToml>("[memories]\nno_memories_if_mcp_or_web_search = true\n")
-            .expect("legacy memories TOML should deserialize");
-    assert!(
-        MemoriesConfig::from(
-            legacy_memories_cfg
-                .memories
-                .expect("legacy memories config")
-        )
-        .disable_on_external_context
-    );
-}
-
-#[tokio::test]
-async fn fresh_memory_profiles_preserve_explicit_version_and_transition_opt_out() {
-    for (settings, expected) in [
-        ("", codex_protocol::MemoryVersion::V2),
-        ("version = 'v1'", codex_protocol::MemoryVersion::V1),
-        ("dual_write = false", codex_protocol::MemoryVersion::V1),
-        (
-            "version = 'v2'\ndual_write = false",
-            codex_protocol::MemoryVersion::V2,
-        ),
-    ] {
-        let home = tempdir().expect("tempdir");
-        let cfg = toml::from_str::<ConfigToml>(&format!(
-            "[features]\nmemories = true\n[memories]\n{settings}"
-        ))
-        .expect("memory config");
-        let config = Config::load_from_base_config_with_overrides(
-            cfg,
-            ConfigOverrides::default(),
-            home.abs(),
-        )
-        .await
-        .expect("load config");
-        assert_eq!(config.memories.version, expected, "{settings}");
-        assert!(!home.path().join("memories").exists());
-    }
-}
-
-#[tokio::test]
-async fn goal_max_token_budget_requires_positive_integer() {
-    let config_toml = toml::from_str::<ConfigToml>("[goals]\nmax_goal_token_budget = 25000\n")
-        .expect("positive goal token budget should deserialize");
-    let config = Config::load_from_base_config_with_overrides(
-        config_toml,
-        ConfigOverrides::default(),
-        tempdir().expect("tempdir").abs(),
-    )
-    .await
-    .expect("positive goal token budget should load");
-    assert_eq!(config.max_goal_token_budget, Some(25_000));
-
-    for invalid in ["0", "-1", "1.5", "\"100\""] {
-        let config = format!("[goals]\nmax_goal_token_budget = {invalid}\n");
-        assert!(
-            toml::from_str::<ConfigToml>(&config).is_err(),
-            "invalid goal token budget should be rejected: {invalid}"
-        );
-    }
-}
-
-#[test]
-fn parses_bundled_skills_config() {
-    let cfg: ConfigToml = toml::from_str(
-        r#"
-[skills]
-include_instructions = false
-max_context_tokens = 1200
-
-[skills.bundled]
-enabled = false
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-
-    assert_eq!(
-        cfg.skills,
-        Some(SkillsConfig {
-            bundled: Some(BundledSkillsConfig { enabled: false }),
-            include_instructions: Some(false),
-            max_context_tokens: std::num::NonZeroUsize::new(1_200),
-            config: Vec::new(),
-        })
-    );
-
-    assert!(toml::from_str::<ConfigToml>("[skills]\nmax_context_tokens = 0\n").is_err());
-}
-
-#[test]
-fn tools_web_search_true_deserializes_to_none() {
-    let cfg: ConfigToml = toml::from_str(
-        r#"
-[tools]
-web_search = true
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-
-    assert_eq!(
-        cfg.tools,
-        Some(ToolsToml {
-            web_search: None,
-            experimental_request_user_input: None,
-            update_plan: None,
-        })
-    );
-}
-
-#[test]
-fn tools_web_search_false_deserializes_to_none() {
-    let cfg: ConfigToml = toml::from_str(
-        r#"
-[tools]
-web_search = false
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-
-    assert_eq!(
-        cfg.tools,
-        Some(ToolsToml {
-            web_search: None,
-            experimental_request_user_input: None,
-            update_plan: None,
-        })
-    );
-}
-
-#[test]
-fn tools_experimental_request_user_input_defaults_to_enabled() {
-    let cfg: ConfigToml = toml::from_str(
-        r#"
-[tools.experimental_request_user_input]
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-
-    assert_eq!(
-        cfg.tools,
-        Some(ToolsToml {
-            web_search: None,
-            experimental_request_user_input: Some(ExperimentalRequestUserInput { enabled: true }),
-            update_plan: None,
-        })
-    );
-}
-
-#[test]
-fn tools_experimental_request_user_input_can_be_disabled() {
-    let cfg: ConfigToml = toml::from_str(
-        r#"
-[tools.experimental_request_user_input]
-enabled = false
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-
-    assert_eq!(
-        cfg.tools,
-        Some(ToolsToml {
-            web_search: None,
-            experimental_request_user_input: Some(ExperimentalRequestUserInput { enabled: false }),
-            update_plan: None,
-        })
-    );
-}
-
-#[tokio::test]
-async fn load_config_resolves_experimental_request_user_input_enabled() -> std::io::Result<()> {
-    let codex_home = tempdir()?;
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            tools: Some(ToolsToml {
-                web_search: None,
-                experimental_request_user_input: Some(ExperimentalRequestUserInput {
-                    enabled: false,
-                }),
-                update_plan: None,
-            }),
-            ..ConfigToml::default()
-        },
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert!(!config.experimental_request_user_input_enabled);
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_resolves_non_prefixed_mcp_tool_servers() -> std::io::Result<()> {
-    let cases = [
-        (
-            "[features]\nnon_prefixed_mcp_tool_names = false\n",
-            None,
-            true,
-        ),
-        (
-            "[features]\nnon_prefixed_mcp_tool_names = true\n",
-            None,
-            false,
-        ),
-        (
-            "[features.non_prefixed_mcp_tool_names]\nenabled = true\n",
-            None,
-            false,
-        ),
-        (
-            "[features.non_prefixed_mcp_tool_names]\nenabled = true\nserver_names = [\"history\", \"notes\"]\n",
-            Some(vec!["history".to_string(), "notes".to_string()]),
-            true,
-        ),
-        (
-            "[features.non_prefixed_mcp_tool_names]\nenabled = true\nserver_names = []\n",
-            Some(Vec::new()),
-            true,
-        ),
-        (
-            "[features.non_prefixed_mcp_tool_names]\nenabled = false\nserver_names = [\"history\"]\n",
-            None,
-            true,
-        ),
-    ];
-
-    for (config_contents, expected_servers, expected_prefix) in cases {
-        let codex_home = tempdir()?;
-        let config_toml = toml::from_str::<ConfigToml>(config_contents)
-            .expect("TOML deserialization should succeed");
-        let config = Config::load_from_base_config_with_overrides(
-            config_toml,
-            ConfigOverrides::default(),
-            codex_home.abs(),
-        )
-        .await?;
-
-        assert_eq!(config.non_prefixed_mcp_tool_servers, expected_servers);
-        assert_eq!(config.prefix_mcp_tool_names(), expected_prefix);
-        let plugins_manager =
-            plugins_manager_for_config(&config, auth_manager_from_optional_auth(/*auth*/ None));
-        let mcp_config = config.to_mcp_config(&plugins_manager).await;
-        assert_eq!(mcp_config.prefix_mcp_tool_names, expected_prefix);
-        assert_eq!(
-            mcp_config.non_prefixed_mcp_tool_servers,
-            expected_servers.unwrap_or_default()
-        );
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_resolves_update_plan_enabled() -> std::io::Result<()> {
-    let codex_home = tempdir()?;
-    for (config_toml, expected_enabled) in [
-        ("", false),
-        ("[tools.update_plan]", false),
-        ("[tools.update_plan]\nenabled = false", false),
-        ("[tools.update_plan]\nenabled = true", true),
-    ] {
-        let config = Config::load_from_base_config_with_overrides(
-            toml::from_str(config_toml).expect("TOML deserialization should succeed"),
-            ConfigOverrides::default(),
-            codex_home.abs(),
-        )
-        .await?;
-
-        assert_eq!(
-            config.update_plan_enabled, expected_enabled,
-            "{config_toml}"
-        );
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_resolves_code_mode_config() -> std::io::Result<()> {
-    let codex_home = tempdir()?;
-    let config_toml: ConfigToml = toml::from_str(
-        r#"
-[code_mode]
-heartbeat_interval_s = 30
-
-[features.code_mode]
-enabled = true
-default_exec_yield_time_ms = 10000
-experimental_show_cell_overhead = true
-tool_input_schema_max_bytes = 36000
-excluded_tool_namespaces = ["mcp__codex_apps", "multi_agent_v1"]
-direct_only_tool_namespaces = ["mcp__history", "mcp__notes"]
-
-[features.code_mode_host]
-enabled = true
-disable_in_process_fallback = true
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-    let config = Config::load_from_base_config_with_overrides(
-        config_toml,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(config.code_mode.default_exec_yield_time_ms, 10_000);
-    assert!(config.code_mode.experimental_show_cell_overhead);
-    assert_eq!(config.code_mode.tool_input_schema_max_bytes, Some(36_000));
-    assert_eq!(
-        config.code_mode.excluded_tool_namespaces,
-        vec!["mcp__codex_apps".to_string(), "multi_agent_v1".to_string()]
-    );
-    assert_eq!(
-        config.code_mode.direct_only_tool_namespaces,
-        vec!["mcp__history".to_string(), "mcp__notes".to_string()]
-    );
-    assert!(config.code_mode.disable_in_process_fallback);
-    assert_eq!(config.code_mode.heartbeat_interval_s, 30);
-    assert!(config.features.enabled(Feature::CodeMode));
-    assert!(config.features.enabled(Feature::CodeModeHost));
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_resolves_response_process_mode() -> std::io::Result<()> {
-    let streaming = r#"[responses]
-process_mode = "streaming"
-"#;
-    let buffered = r#"[responses]
-process_mode = "after_complete_response"
-"#;
-    for (toml, expected) in [
-        ("", ResponseProcessMode::Streaming),
-        (streaming, ResponseProcessMode::Streaming),
-        (buffered, ResponseProcessMode::AfterCompleteResponse),
-    ] {
-        assert_eq!(
-            load_config_from_toml(toml).await?.response_process_mode,
-            expected
-        );
-    }
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_resolves_tool_registry_config() -> std::io::Result<()> {
-    let codex_home = tempdir()?;
-
-    for (config_toml, error_on_tool_collisions, turn_metadata_includes_tool_info) in [
-        ("", false, false),
-        (
-            "[features.tool_registry]\nerror_on_tool_collisions = true\n",
-            true,
-            false,
-        ),
-        (
-            "[features.tool_registry]\nturn_metadata_includes_tool_info = true\n",
-            false,
-            true,
-        ),
-    ] {
-        let config_toml: ConfigToml =
-            toml::from_str(config_toml).expect("TOML deserialization should succeed");
-        let config = Config::load_from_base_config_with_overrides(
-            config_toml,
-            ConfigOverrides::default(),
-            codex_home.abs(),
-        )
-        .await?;
-
-        assert_eq!(
-            config.tool_registry.error_on_tool_collisions,
-            error_on_tool_collisions
-        );
-        assert_eq!(
-            config.tool_registry.turn_metadata_includes_tool_info,
-            turn_metadata_includes_tool_info
-        );
-        assert!(!config.features.enabled(Feature::CodeMode));
-    }
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_resolves_token_budget_config() -> std::io::Result<()> {
-    for (config_toml, expected) in [
-        (
-            "[features]\ntoken_budget = true\n",
-            Some(TokenBudgetConfig::default()),
-        ),
-        (
-            "features.context_management.experimental_mode = true\n",
-            None,
-        ),
-        (
-            r#"
-[features.token_budget]
-enabled = true
-use_history_notes_extension = true
-reminder_threshold_tokens = 16000
-reminder_message_template = "Custom reminder: {n_remaining} tokens."
-guidance_message = "Preserve important state before compaction."
-auto_compact_fallback_prompt = "  Write notes immediately.  "
-auto_compact_fallback_buffer_tokens = 8000
-"#,
-            Some(TokenBudgetConfig {
-                use_history_notes_extension: true,
-                context_window_as_tool_output: false,
-                reminder_threshold_tokens: Some(16_000),
-                reminder_message_template: "Custom reminder: {n_remaining} tokens.".to_string(),
-                guidance_message: Some("Preserve important state before compaction.".to_string()),
-                auto_compact_fallback_prompt: Some("Write notes immediately.".to_string()),
-                auto_compact_fallback_buffer_tokens: Some(8_000),
-            }),
-        ),
-    ] {
-        let codex_home = tempdir()?;
-        let config_toml = toml::from_str(config_toml).expect("TOML should deserialize");
-        let config = Config::load_from_base_config_with_overrides(
-            config_toml,
-            ConfigOverrides::default(),
-            codex_home.abs(),
-        )
-        .await?;
-
-        assert_eq!(
-            config.features.enabled(Feature::TokenBudget),
-            expected.is_some()
-        );
-        if expected.is_none() {
-            assert!(config.features.enabled(Feature::ContextManagement));
-        }
-        assert_eq!(config.token_budget, expected);
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_rejects_overlong_auto_compact_fallback_prompt() -> std::io::Result<()> {
-    let codex_home = tempdir()?;
-    let prompt = "x".repeat(AUTO_COMPACT_FALLBACK_PROMPT_MAX_BYTES + 1);
-    let config_toml = toml::from_str(&format!(
-        "[features.token_budget]\nenabled = true\nauto_compact_fallback_prompt = {prompt:?}\n"
-    ))
-    .expect("TOML should deserialize");
-    let error = Config::load_from_base_config_with_overrides(
-        config_toml,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await
-    .expect_err("overlong fallback prompt should be rejected");
-
-    assert_eq!(error.kind(), std::io::ErrorKind::InvalidInput);
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_rejects_invalid_token_budget_reminder_template() -> std::io::Result<()> {
-    for reminder_message_template in [
-        String::new(),
-        "x".repeat(TOKEN_BUDGET_REMINDER_MESSAGE_TEMPLATE_MAX_BYTES + 1),
-    ] {
-        let codex_home = tempdir()?;
-        let config_toml = toml::from_str(&format!(
-            "[features.token_budget]\nenabled = true\nreminder_message_template = {reminder_message_template:?}\n"
-        ))
-        .expect("TOML should deserialize");
-        let error = Config::load_from_base_config_with_overrides(
-            config_toml,
-            ConfigOverrides::default(),
-            codex_home.abs(),
-        )
-        .await
-        .expect_err("invalid reminder template should be rejected");
-
-        assert_eq!(error.kind(), std::io::ErrorKind::InvalidInput);
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_rejects_non_positive_token_budget_reminder_threshold() -> std::io::Result<()> {
-    for reminder_threshold_tokens in [-1, 0] {
-        let codex_home = tempdir()?;
-        let config_toml = toml::from_str(&format!(
-            "[features.token_budget]\nenabled = true\nreminder_threshold_tokens = {reminder_threshold_tokens}\n"
-        ))
-        .expect("TOML should deserialize");
-        let error = Config::load_from_base_config_with_overrides(
-            config_toml,
-            ConfigOverrides::default(),
-            codex_home.abs(),
-        )
-        .await
-        .expect_err("non-positive reminder threshold should be rejected");
-
-        assert_eq!(error.kind(), std::io::ErrorKind::InvalidInput);
-        assert_eq!(
-            error.to_string(),
-            "features.token_budget.reminder_threshold_tokens must be positive"
-        );
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_rejects_non_positive_auto_compact_fallback_buffer() -> std::io::Result<()> {
-    for auto_compact_fallback_buffer_tokens in [-1, 0] {
-        let codex_home = tempdir()?;
-        let config_toml = toml::from_str(&format!(
-            "[features.token_budget]\nenabled = true\nauto_compact_fallback_prompt = \"Write notes.\"\nauto_compact_fallback_buffer_tokens = {auto_compact_fallback_buffer_tokens}\n"
-        ))
-        .expect("TOML should deserialize");
-        let error = Config::load_from_base_config_with_overrides(
-            config_toml,
-            ConfigOverrides::default(),
-            codex_home.abs(),
-        )
-        .await
-        .expect_err("non-positive fallback buffer should be rejected");
-
-        assert_eq!(error.kind(), std::io::ErrorKind::InvalidInput);
-        assert_eq!(
-            error.to_string(),
-            "features.token_budget.auto_compact_fallback_buffer_tokens must be positive"
-        );
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_rejects_missing_auto_compact_fallback_buffer() -> std::io::Result<()> {
-    let codex_home = tempdir()?;
-    let config_toml = toml::from_str(
-        "[features.token_budget]\nenabled = true\nauto_compact_fallback_prompt = \"Write notes.\"\n",
-    )
-    .expect("TOML should deserialize");
-
-    let error = Config::load_from_base_config_with_overrides(
-        config_toml,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await
-    .expect_err("missing fallback buffer should be rejected");
-    assert_eq!(error.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(
-        error.to_string(),
-        "features.token_budget.auto_compact_fallback_buffer_tokens is required when auto_compact_fallback_prompt is set"
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_resolves_rollout_budget() -> std::io::Result<()> {
-    let codex_home = tempdir()?;
-    let config_toml: ConfigToml = toml::from_str(
-        r#"
-[features.rollout_budget]
-enabled = true
-limit_budget = 100000.5
-reminder_at_remaining_tokens = [50000, 25000, 10000]
-sampling_token_weight = 1.0
-prefill_token_weight = 0.1
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-    let config = Config::load_from_base_config_with_overrides(
-        config_toml,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert!(config.features.enabled(Feature::RolloutBudget));
-    assert!(!config.features.enabled(Feature::TokenBudget));
-    assert_eq!(
-        config.rollout_budget,
-        Some(RolloutBudgetConfig {
-            enforce_limit: true,
-            limit_budget: 100_000.5,
-            reminder_at_context_start: true,
-            reminder_at_remaining_tokens: vec![50_000, 25_000, 10_000],
-            sampling_token_weight: 1.0,
-            prefill_token_weight: 0.1,
-        })
-    );
-    // A persisted integer limit and threshold may differ by one beyond f64's exact range.
-    let legacy: ConfigToml = toml::from_str(
-        "[features.rollout_budget]\nenabled = true\nlimit_tokens = 9007199254740993\nreminder_at_remaining_tokens = [9007199254740992]\n",
-    )
-    .expect("legacy integer budget should deserialize");
-    let persisted = serde_json::to_value(&legacy).expect("serialize persisted config");
-    let persisted_budget = &persisted["features"]["rollout_budget"];
-    assert_eq!(
-        persisted_budget["limit_tokens"].as_i64(),
-        Some(9_007_199_254_740_993)
-    );
-    assert!(persisted_budget.get("limit_budget").is_none());
-    let config = Config::load_from_base_config_with_overrides(
-        legacy,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-    let resolved = config.rollout_budget.expect("legacy budget should resolve");
-    assert_eq!(
-        resolved.reminder_at_remaining_tokens,
-        vec![9_007_199_254_740_992]
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_rejects_invalid_rollout_budget_limits() -> std::io::Result<()> {
-    for (config_toml, expected_error) in [
-        (
-            "[features]\nrollout_budget = true\n",
-            "features.rollout_budget requires limit_tokens or limit_budget when enabled",
-        ),
-        (
-            "[features.rollout_budget]\nenabled = true\n",
-            "features.rollout_budget requires limit_tokens or limit_budget when enabled",
-        ),
-        (
-            "[features.rollout_budget]\nenabled = true\nlimit_tokens = 100\nlimit_budget = 100.5\n",
-            "features.rollout_budget.limit_tokens and limit_budget cannot both be set",
-        ),
-        (
-            "[features.rollout_budget]\nenabled = false\nlimit_tokens = 100\nlimit_budget = 100.5\n",
-            "features.rollout_budget.limit_tokens and limit_budget cannot both be set",
-        ),
-        (
-            "[features.rollout_budget]\nenabled = true\nlimit_tokens = 0\n",
-            "features.rollout_budget allowance must be finite and positive",
-        ),
-        (
-            "[features.rollout_budget]\nenabled = true\nlimit_budget = inf\n",
-            "features.rollout_budget allowance must be finite and positive",
-        ),
-    ] {
-        let codex_home = tempdir()?;
-        let config_toml: ConfigToml =
-            toml::from_str(config_toml).expect("TOML deserialization should succeed");
-        let err = Config::load_from_base_config_with_overrides(
-            config_toml,
-            ConfigOverrides::default(),
-            codex_home.abs(),
-        )
-        .await
-        .expect_err("invalid rollout budget should be rejected");
-
-        assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-        assert_eq!(err.to_string(), expected_error);
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_resolves_current_time_reminder() -> std::io::Result<()> {
-    for (config_toml, expected) in [
-        (
-            r#"
-[features]
-current_time_reminder = true
-"#,
-            CurrentTimeReminderConfig::default(),
-        ),
-        (
-            r#"
-[features.current_time_reminder]
-enabled = true
-reminder_interval_seconds = 0
-clock_source = "external"
-delivery_mode = "after_user_or_tool_output"
-sleep_tool = true
-"#,
-            CurrentTimeReminderConfig {
-                reminder_interval_seconds: 0,
-                clock_source: CurrentTimeSource::External,
-                delivery_mode: CurrentTimeReminderDeliveryMode::AfterUserOrToolOutput,
-                sleep_tool: true,
-            },
-        ),
-    ] {
-        let config = load_config_from_toml(config_toml).await?;
-        assert!(config.features.enabled(Feature::CurrentTimeReminder));
-        assert_eq!(config.current_time_reminder, Some(expected));
-    }
-    Ok(())
-}
-
-async fn load_config_from_toml(config_toml: &str) -> std::io::Result<Config> {
-    let codex_home = tempdir()?;
-    let config_toml = toml::from_str(config_toml).expect("TOML should deserialize");
-    Config::load_from_base_config_with_overrides(
-        config_toml,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await
-}
-
-#[test]
-fn rejects_provider_auth_with_env_key() {
-    let err = toml::from_str::<ConfigToml>(
-        r#"
-[model_providers.corp]
-name = "Corp"
-env_key = "CORP_TOKEN"
-
-[model_providers.corp.auth]
-command = "print-token"
-"#,
-    )
-    .unwrap_err();
-
-    assert!(
-        err.to_string()
-            .contains("model_providers.corp: provider auth cannot be combined with env_key")
-    );
-}
-
-#[test]
-fn rejects_provider_aws_for_custom_provider() {
-    let err = toml::from_str::<ConfigToml>(
-        r#"
-[model_providers.custom]
-name = "Custom Provider"
-
-[model_providers.custom.aws]
-profile = "codex-bedrock"
-"#,
-    )
-    .unwrap_err();
-
-    assert!(
-        err.to_string().contains(
-            "model_providers.custom: provider aws is only supported for `amazon-bedrock`"
-        )
-    );
-}
-
-#[tokio::test]
-async fn managed_residency_warns_about_provider_header_overrides_without_mutating_config()
--> std::io::Result<()> {
-    for enforce_residency in [None, Some(ResidencyRequirement::Us)] {
-        let cfg = toml::from_str::<ConfigToml>(
-            r#"
-model_provider = "custom-openai"
-
-[model_providers.custom-openai]
-name = "OpenAI"
-http_headers = { "X-OpenAI-Internal-Codex-Residency" = "request-override", "x-provider-header" = "preserved" }
-env_http_headers = { "x-openai-internal-codex-residency" = "CODEX_TEST_UNSET_RESIDENCY_HEADER", "x-provider-env-header" = "CODEX_TEST_UNSET_PROVIDER_HEADER" }
-"#,
-        )
-        .expect("existing provider configuration should remain loadable");
-        let requirements = ConfigRequirements {
-            enforce_residency: ConstrainedWithSource::new(
-                Constrained::allow_only(enforce_residency),
-                enforce_residency.map(|_| RequirementSource::Unknown),
-            ),
-            ..Default::default()
-        };
-        let requirements_toml = ConfigRequirementsToml {
-            enforce_residency,
-            ..Default::default()
-        };
-        let config_layer_stack =
-            ConfigLayerStack::new(Vec::new(), requirements, requirements_toml)?;
-        let config = Config::load_config_with_layer_stack(
-            LOCAL_FS.as_ref(),
-            cfg,
-            ConfigOverrides::default(),
-            tempdir()?.abs(),
-            config_layer_stack,
-        )
-        .await?;
-
-        let static_headers = config
-            .model_provider
-            .http_headers
-            .as_ref()
-            .expect("static headers should remain configured");
-        let environment_headers = config
-            .model_provider
-            .env_http_headers
-            .as_ref()
-            .expect("environment-backed headers should remain configured");
-        assert_eq!(
-            static_headers.get("X-OpenAI-Internal-Codex-Residency"),
-            Some(&"request-override".into())
-        );
-        assert_eq!(
-            environment_headers
-                .get(RESIDENCY_HEADER_NAME)
-                .map(String::as_str),
-            Some("CODEX_TEST_UNSET_RESIDENCY_HEADER")
-        );
-        assert_eq!(
-            static_headers.get("x-provider-header"),
-            Some(&"preserved".into())
-        );
-        assert_eq!(
-            environment_headers
-                .get("x-provider-env-header")
-                .map(String::as_str),
-            Some("CODEX_TEST_UNSET_PROVIDER_HEADER")
-        );
-
-        let expected_warning = format!(
-            "Ignoring `{RESIDENCY_HEADER_NAME}` in `model_providers.custom-openai` because managed residency is required."
-        );
-        assert_eq!(
-            config.startup_warnings.contains(&expected_warning),
-            enforce_residency.is_some()
-        );
-    }
-
-    Ok(())
-}
-
-#[test]
-fn accepts_amazon_bedrock_aws_profile_override() {
-    let cfg = toml::from_str::<ConfigToml>(
-        r#"
-[model_providers.amazon-bedrock.aws]
-profile = "codex-bedrock"
-region = "us-west-2"
-"#,
-    )
-    .expect("Amazon Bedrock AWS overrides should deserialize");
-
-    assert_eq!(
-        cfg.model_providers
-            .get("amazon-bedrock")
-            .and_then(|provider| provider.aws.as_ref())
-            .and_then(|aws| aws.profile.as_deref()),
-        Some("codex-bedrock")
-    );
-    assert_eq!(
-        cfg.model_providers
-            .get("amazon-bedrock")
-            .and_then(|provider| provider.aws.as_ref())
-            .and_then(|aws| aws.region.as_deref()),
-        Some("us-west-2")
-    );
-}
-
-#[tokio::test]
-async fn load_config_applies_amazon_bedrock_aws_profile_override() {
-    let cfg = toml::from_str::<ConfigToml>(
-        r#"
-model_provider = "amazon-bedrock"
-
-[model_providers.amazon-bedrock.aws]
-profile = "codex-bedrock"
-region = "us-west-2"
-"#,
-    )
-    .expect("Amazon Bedrock AWS overrides should deserialize");
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        tempdir().expect("tempdir").abs(),
-    )
-    .await
-    .expect("load config");
-
-    assert_eq!(config.model_provider_id, "amazon-bedrock");
-    assert_eq!(
-        config
-            .model_provider
-            .aws
-            .as_ref()
-            .and_then(|aws| aws.profile.as_deref()),
-        Some("codex-bedrock")
-    );
-    assert_eq!(
-        config
-            .model_provider
-            .aws
-            .as_ref()
-            .and_then(|aws| aws.region.as_deref()),
-        Some("us-west-2")
-    );
-}
-
-#[tokio::test]
-async fn load_config_applies_amazon_bedrock_transport_overrides() {
-    let cfg = toml::from_str::<ConfigToml>(
-        r#"
-model_provider = "amazon-bedrock"
-
-[model_providers.amazon-bedrock]
-base_url = "https://bedrock.example.com/v1"
-http_headers = { "X-Custom-Header" = "value" }
-
-[model_providers.amazon-bedrock.auth]
-command = "print-token"
-"#,
-    )
-    .expect("Amazon Bedrock transport overrides should deserialize");
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        tempdir().expect("tempdir").abs(),
-    )
-    .await
-    .expect("load config");
-
-    let mut expected_provider = built_in_model_providers(/*openai_base_url*/ None)
-        .remove("amazon-bedrock")
-        .expect("Amazon Bedrock provider should be built in");
-    expected_provider.base_url = Some("https://bedrock.example.com/v1".to_string());
-    expected_provider.auth = Some(ModelProviderAuthInfo {
-        command: "print-token".to_string(),
-        args: Vec::new(),
-        timeout_ms: std::num::NonZeroU64::new(5_000).expect("timeout should be non-zero"),
-        refresh_interval_ms: 300_000,
-        cwd: std::env::current_dir()
-            .expect("current directory should be available")
-            .try_into()
-            .expect("current directory should be absolute"),
-    });
-    expected_provider
-        .http_headers
-        .get_or_insert_default()
-        .insert("X-Custom-Header".to_string(), "value".into());
-
-    assert_eq!(config.model_provider_id, "amazon-bedrock");
-    assert_eq!(config.model_provider, expected_provider);
-}
-
-#[tokio::test]
-async fn load_config_uses_resolved_cwd_for_default_gcp_auth() {
-    let codex_home = tempdir().expect("tempdir");
-    let workspace = tempdir().expect("tempdir");
-    let cwd = workspace.abs();
-
-    for base_url in [None, Some("https://vertex.example.com/v1")] {
-        let mut cfg = ConfigToml {
-            model_provider: Some("gcp".to_string()),
-            ..Default::default()
-        };
-        if let Some(base_url) = base_url {
-            cfg.model_providers.insert(
-                "gcp".to_string(),
-                ModelProviderInfo {
-                    base_url: Some(base_url.to_string()),
-                    ..Default::default()
-                },
-            );
-        }
-        let config = Config::load_from_base_config_with_overrides(
-            cfg,
-            ConfigOverrides {
-                cwd: Some(cwd.to_path_buf()),
-                ..Default::default()
-            },
-            codex_home.abs(),
-        )
-        .await
-        .expect("load config");
-
-        let mut expected_provider = ModelProviderInfo::create_gcp_provider();
-        expected_provider.base_url = base_url.map(str::to_string);
-        expected_provider.auth = Some(ModelProviderAuthInfo {
-            command: if cfg!(windows) {
-                "gcloud.cmd"
-            } else {
-                "gcloud"
-            }
-            .to_string(),
-            args: vec![
-                "auth".into(),
-                "application-default".into(),
-                "print-access-token".into(),
-            ],
-            timeout_ms: std::num::NonZeroU64::new(30_000).expect("timeout should be non-zero"),
-            refresh_interval_ms: 3_000_000,
-            cwd: cwd.clone(),
-        });
-        assert_eq!(config.model_provider_id, "gcp");
-        assert_eq!(config.model_provider, expected_provider);
-        assert_eq!(config.model_providers.get("gcp"), Some(&expected_provider));
-    }
-}
-
-#[tokio::test]
-async fn load_config_applies_gcp_transport_overrides() {
-    let cfg = toml::from_str::<ConfigToml>(
-        r#"
-model_provider = "gcp"
-
-[model_providers.gcp]
-base_url = "https://vertex.example.com/v1"
-http_headers = { "X-Custom-Header" = "value" }
-
-[model_providers.gcp.auth]
-command = "print-token"
-"#,
-    )
-    .expect("GCP transport overrides should deserialize");
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        tempdir().expect("tempdir").abs(),
-    )
-    .await
-    .expect("load config");
-
-    let mut expected_provider = built_in_model_providers(/*openai_base_url*/ None)
-        .remove("gcp")
-        .expect("GCP provider should be built in");
-    expected_provider.base_url = Some("https://vertex.example.com/v1".to_string());
-    expected_provider.auth = Some(ModelProviderAuthInfo {
-        command: "print-token".to_string(),
-        args: Vec::new(),
-        timeout_ms: std::num::NonZeroU64::new(5_000).expect("timeout should be non-zero"),
-        refresh_interval_ms: 300_000,
-        cwd: std::env::current_dir()
-            .expect("current directory should be available")
-            .try_into()
-            .expect("current directory should be absolute"),
-    });
-    expected_provider.http_headers = Some(std::collections::HashMap::from([(
-        "X-Custom-Header".to_string(),
-        "value".into(),
-    )]));
-
-    assert_eq!(config.model_provider_id, "gcp");
-    assert_eq!(config.model_provider, expected_provider);
-}
-
-#[test]
-fn config_toml_rejects_unsupported_amazon_bedrock_overrides() {
-    let err = toml::from_str::<ConfigToml>(
-        r#"
-model_provider = "amazon-bedrock"
-
-[model_providers.amazon-bedrock]
-name = "Custom Bedrock"
-requires_openai_auth = true
-supports_websockets = true
-"#,
-    )
-    .expect_err("Amazon Bedrock unsupported overrides should fail validation");
-    assert!(err.to_string().contains(
-        "model_providers.amazon-bedrock only supports changing `base_url`, `auth`, `http_headers`, `aws.profile`, `aws.region`, `aws.credential_export`, and `aws.auth_refresh`; other non-default provider fields are not supported"
-    ));
-}
-
-#[test]
-fn config_toml_deserializes_model_availability_nux() {
-    let toml = r#"
-[tui.model_availability_nux]
-"gpt-foo" = 2
-"gpt-bar" = 4
-"#;
-    let cfg: ConfigToml =
-        toml::from_str(toml).expect("TOML deserialization should succeed for TUI NUX");
-
-    assert_eq!(
-        cfg.tui.expect("tui config should deserialize"),
-        Tui {
-            default_hosts: Default::default(),
-            default_cloud_environments: Default::default(),
-            notification_settings: TuiNotificationSettings::default(),
-            animations: true,
-            screen_reader_detection_done: None,
-            effects: Default::default(),
-            rendering: Default::default(),
-            show_tooltips: true,
-            show_server_version_notice: true,
-            auto_recap: true,
-            disable_paste_burst: None,
-            vim_mode_default: false,
-            question_esc_back: true,
-            raw_output_mode: false,
-            fullscreen_transcript: true,
-            collapse_turn_details: true,
-            sidebar_width_percent: None,
-            mouse_scroll_speed: None,
-            copy_on_select: Default::default(),
-            copy_on_select_clear_selection: false,
-            right_click_paste: Default::default(),
-            alternate_screen: AltScreenMode::default(),
-            status_line: None,
-            status_line_provider: None,
-            status_line_use_colors: true,
-            terminal_title: None,
-            theme: None,
-            pet: None,
-            pet_anchor: TuiPetAnchor::Composer,
-            session_picker_view: None,
-            agents_overview_grouping: Default::default(),
-            resume_cwd: None,
-            keymap: TuiKeymap::default(),
-            quick_dials: BTreeMap::new(),
-            model_availability_nux: ModelAvailabilityNuxConfig {
-                shown_count: HashMap::from([
-                    ("gpt-bar".to_string(), 4),
-                    ("gpt-foo".to_string(), 2),
-                ]),
-            },
-            terminal_resize_reflow_max_rows: None,
-        }
-    );
-}
-
-#[test]
-fn config_toml_deserializes_status_line_use_colors_disabled() {
-    let toml = r#"
-[tui]
-status_line_use_colors = false
-"#;
-    let cfg: ConfigToml =
-        toml::from_str(toml).expect("TOML deserialization should succeed for TUI config");
-
-    assert!(
-        !cfg.tui
-            .expect("tui config should deserialize")
-            .status_line_use_colors
-    );
-}
-
-#[test]
-fn config_toml_deserializes_terminal_resize_reflow_config() {
-    let toml = r#"
-[tui]
-terminal_resize_reflow_max_rows = 9000
-"#;
-    let cfg: ConfigToml =
-        toml::from_str(toml).expect("TOML deserialization should succeed for resize reflow config");
-
-    assert_eq!(
-        cfg.tui
-            .expect("tui config should deserialize")
-            .terminal_resize_reflow_max_rows,
-        Some(9000)
-    );
-}
-
-#[tokio::test]
-async fn runtime_config_defaults_model_availability_nux() {
-    let cfg = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        ConfigOverrides::default(),
-        tempdir().expect("tempdir").abs(),
-    )
-    .await
-    .expect("load config");
-
-    assert_eq!(
-        cfg.model_availability_nux,
-        ModelAvailabilityNuxConfig::default()
-    );
-}
-
-#[test]
-fn test_tui_vim_mode_default_true() {
-    let toml = r#"
-        [tui]
-        vim_mode_default = true
-    "#;
-    let parsed: ConfigToml = toml::from_str(toml).expect("deserialize vim_mode_default=true");
-    assert!(
-        parsed
-            .tui
-            .expect("config should include tui section")
-            .vim_mode_default
-    );
-}
-
-#[tokio::test]
-async fn runtime_config_uses_tui_raw_output_mode() {
-    let toml = r#"
-        [tui]
-        raw_output_mode = true
-
-        [tui.presets.1]
-        input = "/model gpt-5.6-sol high fast"
-        label = "fast coding"
-
-        [tui.presets.2]
-        input = "Review the current changes"
-    "#;
-    let cfg_toml: ConfigToml = toml::from_str(toml).expect("deserialize raw_output_mode=true");
-    let cfg = Config::load_from_base_config_with_overrides(
-        cfg_toml,
-        ConfigOverrides::default(),
-        tempdir().expect("tempdir").abs(),
-    )
-    .await
-    .expect("load config");
-
-    assert!(cfg.tui_raw_output_mode);
-    assert_eq!(
-        cfg.tui_quick_dials,
-        [
-            (
-                "1".into(),
-                QuickDial {
-                    input: "/model gpt-5.6-sol high fast".into(),
-                    label: Some("fast coding".into()),
-                },
-            ),
-            (
-                "2".into(),
-                QuickDial {
-                    input: "Review the current changes".into(),
-                    label: None,
-                },
-            ),
-        ]
-        .into(),
-    );
-}
-
-#[tokio::test]
-async fn tui_auto_recap_defaults_and_cli_overrides() -> anyhow::Result<()> {
-    for (toml, override_value, expected) in [
-        ("", None, true),
-        ("[tui]", None, true),
-        ("[tui]\nauto_recap = true", None, true),
-        ("[tui]\nauto_recap = false", None, false),
-        ("[tui]\nauto_recap = true", Some(false), false),
-        ("[tui]\nauto_recap = false", Some(true), true),
-    ] {
-        let codex_home = TempDir::new()?;
-        std::fs::write(codex_home.path().join(CONFIG_TOML_FILE), toml)?;
-        let config = ConfigBuilder::without_managed_config_for_tests()
-            .codex_home(codex_home.path().to_path_buf())
-            .fallback_cwd(Some(codex_home.path().to_path_buf()))
-            .cli_overrides(
-                override_value
-                    .into_iter()
-                    .map(|enabled| ("tui.auto_recap".to_string(), TomlValue::Boolean(enabled)))
-                    .collect(),
-            )
-            .build()
-            .await?;
-
-        assert_eq!(
-            config.tui_auto_recap, expected,
-            "config: {toml}, override: {override_value:?}"
-        );
-    }
-    Ok(())
-}
-
-#[test]
-fn config_toml_deserializes_permission_profiles() {
-    let toml = r#"
-default_permissions = "dev"
-
-[permissions.dev]
-description = "Day-to-day workspace access."
-
-[permissions.dev.workspace_roots]
-"~/code/openai" = true
-"~/code/ignored" = false
-
-[permissions.dev.filesystem]
-":minimal" = "read"
-"/tmp/secret.env" = "deny"
-
-[permissions.dev.filesystem.":workspace_roots"]
-"." = "write"
-"docs" = "read"
-
-[permissions.dev.network]
-enabled = true
-proxy_url = "http://127.0.0.1:43128"
-enable_socks5 = false
-transparent_tcp = false
-allow_upstream_proxy = false
-mode = "full"
-
-[permissions.dev.network.domains]
-"openai.com" = "allow"
-
-[permissions.dev.network.mitm.hooks.github_write]
-host = "api.github.com"
-methods = ["POST", "PUT"]
-path_prefixes = ["/repos/openai/"]
-action = ["strip_auth"]
-
-[permissions.dev.network.mitm.actions.strip_auth]
-strip_request_headers = ["authorization"]
-"#;
-    let cfg: ConfigToml =
-        toml::from_str(toml).expect("TOML deserialization should succeed for permissions profiles");
-
-    assert_eq!(cfg.default_permissions.as_deref(), Some("dev"));
-    assert_eq!(
-        cfg.permissions.expect("[permissions] should deserialize"),
-        PermissionsToml {
-            entries: BTreeMap::from([(
-                "dev".to_string(),
-                PermissionProfileToml {
-                    credentials: None,
-                    description: Some("Day-to-day workspace access.".to_string()),
-                    extends: None,
-                    workspace_roots: Some(WorkspaceRootsToml {
-                        entries: BTreeMap::from([
-                            ("~/code/ignored".to_string(), false),
-                            ("~/code/openai".to_string(), true),
-                        ]),
-                    }),
-                    filesystem: Some(FilesystemPermissionsToml {
-                        glob_scan_max_depth: None,
-                        entries: BTreeMap::from([
-                            (
-                                ":minimal".to_string(),
-                                FilesystemPermissionToml::Access(FileSystemAccessMode::Read),
-                            ),
-                            (
-                                "/tmp/secret.env".to_string(),
-                                FilesystemPermissionToml::Access(FileSystemAccessMode::Deny),
-                            ),
-                            (
-                                ":workspace_roots".to_string(),
-                                FilesystemPermissionToml::Scoped(BTreeMap::from([
-                                    (".".to_string(), FileSystemAccessMode::Write),
-                                    ("docs".to_string(), FileSystemAccessMode::Read),
-                                ])),
-                            ),
-                        ]),
-                    }),
-                    network: Some(NetworkToml {
-                        transparent_tcp: Some(false),
-                        enabled: Some(true),
-                        proxy_url: Some("http://127.0.0.1:43128".to_string()),
-                        enable_socks5: Some(false),
-                        socks_url: None,
-                        enable_socks5_udp: None,
-                        allow_upstream_proxy: Some(false),
-                        dangerously_allow_non_loopback_proxy: None,
-                        dangerously_allow_all_unix_sockets: None,
-                        mode: Some(NetworkMode::Full),
-                        domains: Some(NetworkDomainPermissionsToml {
-                            entries: BTreeMap::from([(
-                                "openai.com".to_string(),
-                                NetworkDomainPermissionToml::Allow,
-                            )]),
-                        }),
-                        unix_sockets: None,
-                        allow_local_binding: None,
-                        mitm: Some(NetworkMitmToml {
-                            version: None,
-                            hooks: Some(IndexMap::from([(
-                                "github_write".to_string(),
-                                NetworkMitmHookToml {
-                                    schemes: Vec::new(),
-                                    ports: Vec::new(),
-                                    host: "api.github.com".to_string(),
-                                    methods: vec!["POST".to_string(), "PUT".to_string()],
-                                    path_prefixes: vec!["/repos/openai/".to_string()],
-                                    query: BTreeMap::new(),
-                                    headers: BTreeMap::new(),
-                                    body: None,
-                                    action: vec!["strip_auth".to_string()],
-                                },
-                            )])),
-                            actions: Some(IndexMap::from([(
-                                "strip_auth".to_string(),
-                                NetworkMitmActionToml {
-                                    body_secret_substitution: None,
-                                    aws_sigv4: None,
-                                    strip_request_headers: vec!["authorization".to_string()],
-                                    inject_request_headers: Vec::new(),
-                                },
-                            )])),
-                        }),
-                    }),
-                },
-            )]),
-        }
-    );
-}
-
-#[test]
-fn config_toml_rejects_empty_mitm_action_reference_list() {
-    let toml = r#"
-default_permissions = "workspace"
-
-[permissions.workspace.network.mitm.hooks.github_write]
-host = "api.github.com"
-methods = ["POST"]
-path_prefixes = ["/repos/openai/"]
-action = []
-
-[permissions.workspace.network.mitm.actions.strip_auth]
-strip_request_headers = ["authorization"]
-"#;
-
-    let err =
-        toml::from_str::<ConfigToml>(toml).expect_err("empty MITM action refs should fail closed");
-
-    assert!(
-        err.to_string()
-            .contains("network.mitm.hooks.github_write.action must not be empty"),
-        "{err}"
-    );
-}
-
-#[test]
-fn config_toml_rejects_empty_mitm_action_definition() {
-    let toml = r#"
-default_permissions = "workspace"
-
-[permissions.workspace.network.mitm.hooks.github_write]
-host = "api.github.com"
-methods = ["POST"]
-path_prefixes = ["/repos/openai/"]
-action = ["strip_auth"]
-
-[permissions.workspace.network.mitm.actions.strip_auth]
-"#;
-
-    let err = toml::from_str::<ConfigToml>(toml)
-        .expect_err("empty MITM action definitions should fail closed");
-
-    assert!(
-        err.to_string()
-            .contains("network.mitm.actions.strip_auth must define at least one operation"),
-        "{err}"
-    );
-}
-
-#[test]
-fn permissions_profile_network_to_proxy_config_preserves_mitm_hooks() {
-    let network = NetworkToml {
-        mode: Some(NetworkMode::Full),
-        mitm: Some(NetworkMitmToml {
-            version: None,
-            hooks: Some(IndexMap::from([(
-                "github_write".to_string(),
-                NetworkMitmHookToml {
-                    schemes: Vec::new(),
-                    ports: Vec::new(),
-                    host: "api.github.com".to_string(),
-                    methods: vec!["POST".to_string()],
-                    path_prefixes: vec!["/repos/openai/".to_string()],
-                    action: vec!["strip_auth".to_string()],
-                    ..NetworkMitmHookToml::default()
-                },
-            )])),
-            actions: Some(IndexMap::from([(
-                "strip_auth".to_string(),
-                NetworkMitmActionToml {
-                    body_secret_substitution: None,
-                    aws_sigv4: None,
-                    strip_request_headers: vec!["authorization".to_string()],
-                    inject_request_headers: Vec::new(),
-                },
-            )])),
-        }),
-        ..NetworkToml::default()
-    };
-
-    let config = network.to_network_proxy_config();
-
-    assert_eq!(config.mode, NetworkMode::Full);
-    assert!(config.mitm);
-    assert_eq!(config.mitm_hooks.len(), 1);
-    assert_eq!(config.mitm_hooks[0].host, "api.github.com");
-    assert_eq!(
-        config.mitm_hooks[0].matcher.methods,
-        vec!["POST".to_string()]
-    );
-    assert_eq!(
-        config.mitm_hooks[0].actions.strip_request_headers,
-        vec!["authorization".to_string()]
-    );
-}
-
-#[test]
-fn permissions_profile_network_to_proxy_config_preserves_mitm_hook_declaration_order() {
-    let toml = r#"
-default_permissions = "workspace"
-
-[permissions.workspace.network.mitm.actions.noop]
-strip_request_headers = ["authorization"]
-
-[permissions.workspace.network.mitm.hooks.z_first]
-host = "api.github.com"
-methods = ["POST"]
-path_prefixes = ["/repos/openai/"]
-action = ["noop"]
-
-[permissions.workspace.network.mitm.hooks.a_second]
-host = "api.github.com"
-methods = ["POST"]
-path_prefixes = ["/repos/"]
-action = ["noop"]
-"#;
-    let cfg: ConfigToml = toml::from_str(toml).expect("permissions profile should deserialize");
-    let permissions = cfg.permissions.expect("permissions should deserialize");
-    let network = permissions
-        .entries
-        .get("workspace")
-        .expect("workspace profile should exist")
-        .network
-        .as_ref()
-        .expect("network profile should exist");
-
-    let config = network.to_network_proxy_config();
-
-    assert_eq!(config.mitm_hooks.len(), 2);
-    assert_eq!(
-        config.mitm_hooks[0].matcher.path_prefixes,
-        vec!["/repos/openai/".to_string()]
-    );
-    assert_eq!(
-        config.mitm_hooks[1].matcher.path_prefixes,
-        vec!["/repos/".to_string()]
-    );
-}
-
-#[tokio::test]
-async fn permissions_profiles_proxy_policy_does_not_start_managed_network_proxy_without_feature()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    std::fs::write(cwd.path().join(".git"), "gitdir: nowhere")?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some("dev".to_string()),
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([(
-                    "dev".to_string(),
-                    PermissionProfileToml {
-                        credentials: None,
-                        description: None,
-                        extends: None,
-                        workspace_roots: None,
-                        filesystem: Some(FilesystemPermissionsToml {
-                            glob_scan_max_depth: None,
-                            entries: BTreeMap::from([(
-                                ":minimal".to_string(),
-                                FilesystemPermissionToml::Access(FileSystemAccessMode::Read),
-                            )]),
-                        }),
-                        network: Some(NetworkToml {
-                            enabled: Some(true),
-                            ..Default::default()
-                        }),
-                    },
-                )]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-    assert_eq!(
-        config.permissions.network_sandbox_policy(),
-        NetworkSandboxPolicy::Enabled
-    );
-    assert!(
-        config.permissions.network.is_none(),
-        "bare profile network.enabled should not start the managed network proxy"
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn permissions_profiles_proxy_policy_starts_managed_network_proxy() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    std::fs::write(cwd.path().join(".git"), "gitdir: nowhere")?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some("dev".to_string()),
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([(
-                    "dev".to_string(),
-                    PermissionProfileToml {
-                        credentials: None,
-                        description: None,
-                        extends: None,
-                        workspace_roots: None,
-                        filesystem: Some(FilesystemPermissionsToml {
-                            glob_scan_max_depth: None,
-                            entries: BTreeMap::from([(
-                                ":minimal".to_string(),
-                                FilesystemPermissionToml::Access(FileSystemAccessMode::Read),
-                            )]),
-                        }),
-                        network: Some(NetworkToml {
-                            enabled: Some(true),
-                            proxy_url: Some("http://127.0.0.1:43128".to_string()),
-                            enable_socks5: Some(false),
-                            ..Default::default()
-                        }),
-                    },
-                )]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-    assert_eq!(
-        config.permissions.network_sandbox_policy(),
-        NetworkSandboxPolicy::Enabled
-    );
-    assert!(
-        config.permissions.network.is_none(),
-        "profile proxy policy should not start the managed network proxy without the feature"
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn network_proxy_feature_is_no_op_without_sandbox_network() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            features: Some(toml::from_str("network_proxy = true").expect("valid features")),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.permissions.network_sandbox_policy(),
-        NetworkSandboxPolicy::Restricted
-    );
-    assert!(
-        config.permissions.network.is_none(),
-        "network_proxy should not start the managed network proxy while network access is off"
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn network_proxy_feature_matrix_preserves_sandbox_network_semantics() -> std::io::Result<()> {
-    #[derive(Clone, Copy)]
-    enum Surface {
-        PermissionProfile,
-        LegacyWorkspaceWrite,
-    }
-
-    struct Case {
-        name: &'static str,
-        surface: Surface,
-        network_enabled: bool,
-        proxy_enabled: bool,
-        expected_network_policy: NetworkSandboxPolicy,
-    }
-
-    let cases = [
-        Case {
-            name: "permission profile network disabled without proxy",
-            surface: Surface::PermissionProfile,
-            network_enabled: false,
-            proxy_enabled: false,
-            expected_network_policy: NetworkSandboxPolicy::Restricted,
-        },
-        Case {
-            name: "permission profile network disabled with proxy",
-            surface: Surface::PermissionProfile,
-            network_enabled: false,
-            proxy_enabled: true,
-            expected_network_policy: NetworkSandboxPolicy::Restricted,
-        },
-        Case {
-            name: "permission profile network enabled without proxy",
-            surface: Surface::PermissionProfile,
-            network_enabled: true,
-            proxy_enabled: false,
-            expected_network_policy: NetworkSandboxPolicy::Enabled,
-        },
-        Case {
-            name: "permission profile network enabled with proxy",
-            surface: Surface::PermissionProfile,
-            network_enabled: true,
-            proxy_enabled: true,
-            expected_network_policy: NetworkSandboxPolicy::Enabled,
-        },
-        Case {
-            name: "legacy workspace write network disabled without proxy",
-            surface: Surface::LegacyWorkspaceWrite,
-            network_enabled: false,
-            proxy_enabled: false,
-            expected_network_policy: NetworkSandboxPolicy::Restricted,
-        },
-        Case {
-            name: "legacy workspace write network disabled with proxy",
-            surface: Surface::LegacyWorkspaceWrite,
-            network_enabled: false,
-            proxy_enabled: true,
-            expected_network_policy: NetworkSandboxPolicy::Restricted,
-        },
-        Case {
-            name: "legacy workspace write network enabled without proxy",
-            surface: Surface::LegacyWorkspaceWrite,
-            network_enabled: true,
-            proxy_enabled: false,
-            expected_network_policy: NetworkSandboxPolicy::Enabled,
-        },
-        Case {
-            name: "legacy workspace write network enabled with proxy",
-            surface: Surface::LegacyWorkspaceWrite,
-            network_enabled: true,
-            proxy_enabled: true,
-            expected_network_policy: NetworkSandboxPolicy::Enabled,
-        },
-    ];
-
-    for case in cases {
-        let codex_home = TempDir::new()?;
-        let cwd = TempDir::new()?;
-        std::fs::write(cwd.path().join(".git"), "gitdir: nowhere")?;
-        let features = case
-            .proxy_enabled
-            .then(|| toml::from_str("network_proxy = true").expect("valid features"));
-        let base_config = match case.surface {
-            Surface::PermissionProfile => ConfigToml {
-                default_permissions: Some("dev".to_string()),
-                permissions: Some(PermissionsToml {
-                    entries: BTreeMap::from([(
-                        "dev".to_string(),
-                        PermissionProfileToml {
-                            credentials: None,
-                            description: None,
-                            extends: None,
-                            workspace_roots: None,
-                            filesystem: Some(FilesystemPermissionsToml {
-                                glob_scan_max_depth: None,
-                                entries: BTreeMap::from([(
-                                    ":minimal".to_string(),
-                                    FilesystemPermissionToml::Access(FileSystemAccessMode::Read),
-                                )]),
-                            }),
-                            network: Some(NetworkToml {
-                                enabled: Some(case.network_enabled),
-                                ..Default::default()
-                            }),
-                        },
-                    )]),
-                }),
-                features,
-                ..Default::default()
-            },
-            Surface::LegacyWorkspaceWrite => ConfigToml {
-                sandbox_mode: Some(SandboxMode::WorkspaceWrite),
-                sandbox_workspace_write: Some(SandboxWorkspaceWrite {
-                    network_access: case.network_enabled,
-                    ..Default::default()
-                }),
-                windows: Some(WindowsToml {
-                    sandbox: Some(WindowsSandboxModeToml::Elevated),
-                    ..Default::default()
-                }),
-                features,
-                ..Default::default()
-            },
-        };
-        let config = Config::load_from_base_config_with_overrides(
-            base_config,
-            ConfigOverrides {
-                cwd: Some(cwd.path().to_path_buf()),
-                ..Default::default()
-            },
-            codex_home.abs(),
-        )
-        .await?;
-
-        assert_eq!(
-            config.permissions.network_sandbox_policy(),
-            case.expected_network_policy,
-            "{}",
-            case.name
-        );
-        assert_eq!(
-            config.permissions.network.is_some(),
-            case.network_enabled && case.proxy_enabled,
-            "{}",
-            case.name
-        );
-    }
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn network_proxy_cli_overrides_merge_toggle_with_proxy_config() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"
-sandbox_mode = "workspace-write"
-
-[sandbox_workspace_write]
-network_access = true
-
-[windows]
-sandbox = "elevated"
-"#,
-    )?;
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .cli_overrides(vec![
-            (
-                "features.network_proxy.enabled".to_string(),
-                toml::Value::Boolean(true),
-            ),
-            (
-                "features.network_proxy.enable_socks5".to_string(),
-                toml::Value::Boolean(false),
-            ),
-        ])
-        .harness_overrides(ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        })
-        .build()
-        .await?;
-
-    assert_eq!(
-        config.permissions.network_sandbox_policy(),
-        NetworkSandboxPolicy::Enabled
-    );
-    let network = config
-        .permissions
-        .network
-        .as_ref()
-        .expect("network_proxy should start the managed network proxy");
-    assert_eq!(network.proxy_host_and_port(), "127.0.0.1:3128");
-    assert!(!network.socks_enabled());
-    Ok(())
-}
-
-#[tokio::test]
-async fn respect_system_proxy_feature_resolves_enabled() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            features: Some(
-                toml::from_str(
-                    r#"
-respect_system_proxy = true
-"#,
-                )
-                .expect("valid features"),
-            ),
-            ..Default::default()
-        },
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert!(config.respect_system_proxy);
-    assert_eq!(
-        config.http_client_factory().outbound_proxy_policy(),
-        codex_http_client::OutboundProxyPolicy::RespectSystemProxy
-    );
-    assert_eq!(
-        config
-            .auth_route_config()
-            .http_client_factory()
-            .outbound_proxy_policy(),
-        codex_http_client::OutboundProxyPolicy::RespectSystemProxy
-    );
-    assert_eq!(
-        config
-            .plugins_config_input()
-            .remote_plugin_service_config(/*runtime_auth*/ None),
-        codex_core_plugins::remote::RemotePluginServiceConfig::new(
-            config.chatgpt_base_url,
-            codex_http_client::HttpClientFactory::new(
-                codex_http_client::OutboundProxyPolicy::RespectSystemProxy,
-            ),
-            /*product_sku*/ None,
-        )
-    );
-    Ok(())
-}
-
-#[test]
-fn bootstrap_respect_system_proxy_honors_feature_requirements() -> std::io::Result<()> {
-    let configured = ConfigToml {
-        features: Some(
-            toml::from_str(
-                r#"
-respect_system_proxy = true
-"#,
-            )
-            .expect("valid features"),
-        ),
-        ..Default::default()
-    };
-    let disabled = Sourced::new(
-        FeatureRequirementsToml {
-            entries: BTreeMap::from([("respect_system_proxy".to_string(), false)]),
-            ..Default::default()
-        },
-        RequirementSource::Unknown,
-    );
-    assert!(!resolve_bootstrap_respect_system_proxy(
-        &configured,
-        Some(&disabled)
-    )?);
-    assert_eq!(
-        resolve_bootstrap_auth_route_config(&configured, Some(&disabled))?
-            .http_client_factory()
-            .outbound_proxy_policy(),
-        codex_http_client::OutboundProxyPolicy::ReqwestDefault
-    );
-    assert!(
-        resolve_bootstrap_http_client_factory(&configured, Some(&disabled))?
-            .allows_system_proxy_fallback()
-    );
-
-    let configured = ConfigToml::default();
-    let enabled = Sourced::new(
-        FeatureRequirementsToml {
-            entries: BTreeMap::from([("respect_system_proxy".to_string(), true)]),
-            ..Default::default()
-        },
-        RequirementSource::Unknown,
-    );
-    assert!(resolve_bootstrap_respect_system_proxy(
-        &configured,
-        Some(&enabled)
-    )?);
-    assert_eq!(
-        resolve_bootstrap_auth_route_config(&configured, Some(&enabled))?
-            .http_client_factory()
-            .outbound_proxy_policy(),
-        codex_http_client::OutboundProxyPolicy::RespectSystemProxy
-    );
-    assert!(
-        !resolve_bootstrap_http_client_factory(&configured, Some(&enabled))?
-            .allows_system_proxy_fallback()
-    );
-    assert!(
-        resolve_bootstrap_http_client_factory(&configured, /*feature_requirements*/ None)?
-            .allows_system_proxy_fallback()
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn system_proxy_fallback_config_matches_bootstrap() -> std::io::Result<()> {
-    for (features, expected_fallback, expected_policy) in [
-        (
-            "",
-            true,
-            codex_http_client::OutboundProxyPolicy::ReqwestDefault,
-        ),
-        (
-            "respect_system_proxy = false",
-            true,
-            codex_http_client::OutboundProxyPolicy::ReqwestDefault,
-        ),
-        (
-            "system_proxy_fallback = false",
-            false,
-            codex_http_client::OutboundProxyPolicy::ReqwestDefault,
-        ),
-        (
-            "respect_system_proxy = true",
-            false,
-            codex_http_client::OutboundProxyPolicy::RespectSystemProxy,
-        ),
-        (
-            "respect_system_proxy = true\nsystem_proxy_fallback = false",
-            false,
-            codex_http_client::OutboundProxyPolicy::RespectSystemProxy,
-        ),
-    ] {
-        let codex_home = TempDir::new()?;
-        std::fs::write(
-            codex_home.path().join(CONFIG_TOML_FILE),
-            format!("[features]\n{features}\n"),
-        )?;
-        let config = ConfigBuilder::without_managed_config_for_tests()
-            .codex_home(codex_home.path().to_path_buf())
-            .build()
-            .await?;
-        let bootstrap = ConfigToml {
-            features: Some(toml::from_str(features).expect("valid feature configuration")),
-            ..Default::default()
-        };
-        let factory =
-            resolve_bootstrap_http_client_factory(&bootstrap, /*feature_requirements*/ None)?;
-        assert_eq!(
-            factory.allows_system_proxy_fallback(),
-            expected_fallback,
-            "{features}"
-        );
-        assert_eq!(
-            factory.outbound_proxy_policy(),
-            expected_policy,
-            "{features}"
-        );
-        assert_eq!(config.http_client_factory(), factory, "{features}");
-        assert_eq!(
-            config.auth_route_config().http_client_factory(),
-            &factory,
-            "{features}"
-        );
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn system_proxy_fallback_honors_feature_requirements() -> std::io::Result<()> {
-    for (configured, required) in [(true, false), (false, true)] {
-        let cfg = ConfigToml {
-            features: Some(
-                toml::from_str(&format!("system_proxy_fallback = {configured}"))
-                    .expect("valid features"),
-            ),
-            ..Default::default()
-        };
-        let requirements = Sourced::new(
-            FeatureRequirementsToml {
-                entries: BTreeMap::from([("system_proxy_fallback".to_string(), required)]),
-                ..Default::default()
-            },
-            RequirementSource::Unknown,
-        );
-        let bootstrap = resolve_bootstrap_http_client_factory(&cfg, Some(&requirements))?;
-        assert_eq!(bootstrap.allows_system_proxy_fallback(), required);
-        let codex_home = TempDir::new()?;
-        std::fs::write(
-            codex_home.path().join(CONFIG_TOML_FILE),
-            format!("[features]\nsystem_proxy_fallback = {configured}\n"),
-        )?;
-        let config = ConfigBuilder::without_managed_config_for_tests()
-            .codex_home(codex_home.path().to_path_buf())
-            .cloud_config_bundle(
-                CloudConfigBundleFixture::loader_with_enterprise_requirement(format!(
-                    "[features]\nsystem_proxy_fallback = {required}\n"
-                )),
-            )
-            .build()
-            .await?;
-        assert_eq!(config.http_client_factory(), bootstrap);
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn respect_system_proxy_cli_override_enables_feature() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"
-[features]
-respect_system_proxy = false
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .cli_overrides(vec![(
-            "features.respect_system_proxy".to_string(),
-            toml::Value::Boolean(true),
-        )])
-        .build()
-        .await?;
-
-    assert!(config.respect_system_proxy);
-    Ok(())
-}
-
-#[tokio::test]
-async fn experimental_network_requirements_enable_proxy_without_feature() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"
-[experimental_network]
-enabled = true
-"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert!(!config.features.enabled(Feature::NetworkProxy));
-    assert!(config.managed_network_requirements_enabled());
-    assert!(
-        config
-            .permissions
-            .network
-            .as_ref()
-            .expect("experimental_network should configure the managed proxy")
-            .enabled()
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn managed_network_requirements_ignore_disabled_proxy_feature_config() -> std::io::Result<()>
-{
-    let feature_config = r#"
-[features.network_proxy]
-enabled = true
-dangerously_allow_all_unix_sockets = true
-allow_local_binding = true
-domains = { "unmanaged.example" = "allow" }
-unix_sockets = { "/tmp/unmanaged.sock" = "allow" }
-"#;
-    let requirements = r#"
-default_permissions = "managed-primary"
-
-[features]
-network_proxy = false
-
-[allowed_permission_profiles]
-managed-primary = true
-managed-secondary = true
-
-[permissions.network]
-enabled = true
-allow_upstream_proxy = false
-domains = { "shared.example" = "allow", "blocked.example" = "deny" }
-
-[permissions.managed-primary]
-extends = ":workspace"
-
-[permissions.managed-primary.network]
-enabled = true
-proxy_url = "http://127.0.0.1:43128"
-dangerously_allow_all_unix_sockets = false
-domains = { "primary.example" = "allow" }
-unix_sockets = { "/tmp/primary.sock" = "allow" }
-
-[permissions.managed-secondary]
-extends = "managed-primary"
-
-[permissions.managed-secondary.network]
-proxy_url = "http://127.0.0.1:43129"
-"#;
-    let mut baseline: Option<(NetworkProxySpec, NetworkProxySpec)> = None;
-
-    for source in ["baseline", "user", "trusted project"] {
-        let codex_home = TempDir::new()?;
-        let workspace = TempDir::new()?;
-        let workspace_key = TomlValue::String(project_trust_key(workspace.path()));
-        let user_features = if source == "user" { feature_config } else { "" };
-        std::fs::write(
-            codex_home.path().join(CONFIG_TOML_FILE),
-            format!(
-                r#"
-[projects.{workspace_key}]
-trust_level = "trusted"
-{user_features}
-"#
-            ),
-        )?;
-        if source == "trusted project" {
-            let project_config_dir = workspace.path().join(".codex");
-            std::fs::create_dir_all(&project_config_dir)?;
-            std::fs::write(project_config_dir.join(CONFIG_TOML_FILE), feature_config)?;
-        }
-
-        let config = ConfigBuilder::without_managed_config_for_tests()
-            .codex_home(codex_home.path().to_path_buf())
-            .harness_overrides(ConfigOverrides {
-                cwd: Some(workspace.path().to_path_buf()),
-                ..Default::default()
-            })
-            .cloud_config_bundle(
-                CloudConfigBundleFixture::loader_with_enterprise_requirement(requirements),
-            )
-            .build()
-            .await?;
-
-        assert!(!config.features.enabled(Feature::NetworkProxy), "{source}");
-        assert!(config.managed_network_requirements_enabled(), "{source}");
-        let active_profile = config
-            .permissions
-            .active_permission_profile()
-            .expect("managed profile should be active");
-        let initial = config
-            .permissions
-            .network
-            .as_ref()
-            .expect("shared requirements should enable the proxy");
-        let mut selected_profile = active_profile;
-        selected_profile.id = "managed-secondary".to_string();
-        let reselected = config
-            .network_proxy_spec_for_active_permission_profile(
-                &selected_profile,
-                config.permissions.permission_profile(),
-            )?
-            .expect("reselected managed profile should retain the proxy");
-
-        if let Some((baseline_initial, baseline_reselected)) = &baseline {
-            assert_eq!(initial, baseline_initial, "{source} initial");
-            assert_eq!(&reselected, baseline_reselected, "{source} reselected");
-        } else {
-            assert!(initial.enabled());
-            assert!(reselected.enabled());
-            assert_eq!(initial.proxy_host_and_port(), "127.0.0.1:43128");
-            assert_eq!(reselected.proxy_host_and_port(), "127.0.0.1:43129");
-            baseline = Some((initial.clone(), reselected));
-        }
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn network_proxy_feature_uses_profile_network_proxy_settings() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            features: Some(toml::from_str("network_proxy = true").expect("valid features")),
-            default_permissions: Some("dev".to_string()),
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([(
-                    "dev".to_string(),
-                    PermissionProfileToml {
-                        credentials: None,
-                        description: None,
-                        extends: None,
-                        workspace_roots: None,
-                        filesystem: Some(FilesystemPermissionsToml {
-                            glob_scan_max_depth: None,
-                            entries: BTreeMap::from([(
-                                ":minimal".to_string(),
-                                FilesystemPermissionToml::Access(FileSystemAccessMode::Read),
-                            )]),
-                        }),
-                        network: Some(NetworkToml {
-                            enabled: Some(true),
-                            proxy_url: Some("http://127.0.0.1:43128".to_string()),
-                            enable_socks5: Some(false),
-                            ..Default::default()
-                        }),
-                    },
-                )]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.permissions.network_sandbox_policy(),
-        NetworkSandboxPolicy::Enabled
-    );
-    let network = config
-        .permissions
-        .network
-        .as_ref()
-        .expect("network_proxy should start the managed network proxy");
-    assert_eq!(network.proxy_host_and_port(), "127.0.0.1:43128");
-    assert!(!network.socks_enabled());
-    Ok(())
-}
-
-#[tokio::test]
-async fn disabled_network_proxy_feature_does_not_start_profile_proxy_policy() -> std::io::Result<()>
-{
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            features: Some(
-                toml::from_str(
-                    r#"
-[network_proxy]
-enabled = false
-"#,
-                )
-                .expect("valid features"),
-            ),
-            default_permissions: Some("dev".to_string()),
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([(
-                    "dev".to_string(),
-                    PermissionProfileToml {
-                        credentials: None,
-                        description: None,
-                        extends: None,
-                        workspace_roots: None,
-                        filesystem: Some(FilesystemPermissionsToml {
-                            glob_scan_max_depth: None,
-                            entries: BTreeMap::from([(
-                                ":minimal".to_string(),
-                                FilesystemPermissionToml::Access(FileSystemAccessMode::Read),
-                            )]),
-                        }),
-                        network: Some(NetworkToml {
-                            enabled: Some(true),
-                            proxy_url: Some("http://127.0.0.1:43128".to_string()),
-                            enable_socks5: Some(false),
-                            ..Default::default()
-                        }),
-                    },
-                )]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert!(!config.features.enabled(Feature::NetworkProxy));
-    assert!(
-        config.permissions.network.is_none(),
-        "disabled feature should keep profile proxy policy from starting the managed proxy"
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn permissions_profiles_network_disabled_by_default_does_not_start_proxy()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    std::fs::write(cwd.path().join(".git"), "gitdir: nowhere")?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some("dev".to_string()),
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([(
-                    "dev".to_string(),
-                    PermissionProfileToml {
-                        credentials: None,
-                        description: None,
-                        extends: None,
-                        workspace_roots: None,
-                        filesystem: Some(FilesystemPermissionsToml {
-                            glob_scan_max_depth: None,
-                            entries: BTreeMap::from([(
-                                ":minimal".to_string(),
-                                FilesystemPermissionToml::Access(FileSystemAccessMode::Read),
-                            )]),
-                        }),
-                        network: Some(NetworkToml {
-                            domains: Some(NetworkDomainPermissionsToml {
-                                entries: BTreeMap::from([(
-                                    "openai.com".to_string(),
-                                    NetworkDomainPermissionToml::Allow,
-                                )]),
-                            }),
-                            ..Default::default()
-                        }),
-                    },
-                )]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert!(config.permissions.network.is_none());
-    Ok(())
-}
-
-#[tokio::test]
-async fn default_permissions_profile_populates_runtime_permissions() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    std::fs::create_dir_all(cwd.path().join("docs"))?;
-    std::fs::write(cwd.path().join(".git"), "gitdir: nowhere")?;
-
-    let cfg = ConfigToml {
-        default_permissions: Some("dev".to_string()),
-        permissions: Some(PermissionsToml {
-            entries: BTreeMap::from([(
-                "dev".to_string(),
-                PermissionProfileToml {
-                    credentials: None,
-                    description: None,
-                    extends: None,
-                    workspace_roots: None,
-                    filesystem: Some(FilesystemPermissionsToml {
-                        glob_scan_max_depth: None,
-                        entries: BTreeMap::from([
-                            (
-                                ":minimal".to_string(),
-                                FilesystemPermissionToml::Access(FileSystemAccessMode::Read),
-                            ),
-                            (
-                                ":workspace_roots".to_string(),
-                                FilesystemPermissionToml::Scoped(BTreeMap::from([
-                                    (".".to_string(), FileSystemAccessMode::Write),
-                                    ("docs".to_string(), FileSystemAccessMode::Read),
-                                ])),
-                            ),
-                        ]),
-                    }),
-                    network: None,
-                },
-            )]),
-        }),
-        ..Default::default()
-    };
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    let cwd_root = cwd.path().abs();
-    assert_eq!(
-        config.permissions.file_system_sandbox_policy(),
-        FileSystemSandboxPolicy::restricted(vec![
-            FileSystemSandboxEntry {
-                path: FileSystemPath::Special {
-                    value: FileSystemSpecialPath::Minimal,
-                },
-                access: FileSystemAccessMode::Read,
-                missing_path_behavior: None,
-            },
-            FileSystemSandboxEntry {
-                path: FileSystemPath::Path {
-                    path: cwd_root.clone().into(),
-                },
-                access: FileSystemAccessMode::Write,
-                missing_path_behavior: None,
-            },
-            FileSystemSandboxEntry {
-                path: FileSystemPath::Path {
-                    path: cwd_root.join("docs").into(),
-                },
-                access: FileSystemAccessMode::Read,
-                missing_path_behavior: None,
-            },
-        ]),
-    );
-    assert!(
-        !config
-            .permissions
-            .file_system_sandbox_policy()
-            .can_write_local_path_with_cwd(&cwd.path().join(".git"), cwd.path())
-    );
-    assert_eq!(
-        config.permissions.network_sandbox_policy(),
-        NetworkSandboxPolicy::Restricted
-    );
-    assert_eq!(
-        config
-            .permissions
-            .active_permission_profile()
-            .as_ref()
-            .map(|active| active.id.as_str()),
-        Some("dev")
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn default_permissions_extended_profile_preserves_parent_metadata() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    std::fs::write(cwd.path().join(".git"), "gitdir: nowhere")?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some("dev".to_string()),
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([
-                    (
-                        "base".to_string(),
-                        PermissionProfileToml {
-                            credentials: None,
-                            description: None,
-                            extends: None,
-                            workspace_roots: None,
-                            filesystem: Some(FilesystemPermissionsToml {
-                                glob_scan_max_depth: None,
-                                entries: BTreeMap::from([(
-                                    ":minimal".to_string(),
-                                    FilesystemPermissionToml::Access(FileSystemAccessMode::Read),
-                                )]),
-                            }),
-                            network: None,
-                        },
-                    ),
-                    (
-                        "dev".to_string(),
-                        PermissionProfileToml {
-                            credentials: None,
-                            description: None,
-                            extends: Some("base".to_string()),
-                            workspace_roots: None,
-                            filesystem: None,
-                            network: None,
-                        },
-                    ),
-                ]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.permissions.active_permission_profile(),
-        Some(ActivePermissionProfile {
-            id: "dev".to_string(),
-            extends: Some("base".to_string()),
-        })
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn permission_profile_override_populates_runtime_permissions() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let permission_profile = PermissionProfile::Disabled;
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            permission_profile: Some(permission_profile.clone()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.permissions.effective_permission_profile(),
-        permission_profile
-    );
-    assert_eq!(config.permissions.active_permission_profile(), None);
-    Ok(())
-}
-
-#[test_case::test_case(false, None, "", None; "canonical")]
-#[test_case::test_case(true, None, "", None; "materialized")]
-#[test_case::test_case(true, Some(8), "glob_scan_max_depth = 2\n'~/**/*.key' = 'deny'", Some(8); "saved glob depth wins")]
-#[test_case::test_case(true, Some(2), "glob_scan_max_depth = 8\n'~/**/*.key' = 'deny'", Some(8); "configured glob depth wins")]
-#[test_case::test_case(true, None, "glob_scan_max_depth = 2\n'~/**/*.key' = 'deny'", None; "saved globs stay unbounded")]
-#[test_case::test_case(true, Some(8), "'~/**/*.key' = 'deny'", None; "configured globs stay unbounded")]
-#[test_case::test_case(true, Some(8), "", Some(8); "saved depth survives absent configured globs")]
-#[test_case::test_case(true, Some(8), "glob_scan_max_depth = 2", Some(8); "ignore depth without configured globs")]
-#[tokio::test]
-async fn persisted_read_only_respects_read_allowlist_and_drops_default_proxy(
-    materialized: bool,
-    saved_glob_depth: Option<usize>,
-    configured_filesystem: &str,
-    expected_glob_depth: Option<usize>,
-) -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let private = cwd.abs().join("private");
-    let saved = if materialized {
-        let mut file_system = FileSystemSandboxPolicy::restricted(vec![
-            FileSystemSandboxEntry::new(codex_home.abs().into(), FileSystemAccessMode::Read),
-            FileSystemSandboxEntry::new(private.clone().into(), FileSystemAccessMode::Deny),
-            FileSystemSandboxEntry::new(
-                FileSystemPath::GlobPattern {
-                    pattern: format!("{}/**/.env", cwd.path().display()),
-                },
-                FileSystemAccessMode::Deny,
-            ),
-        ]);
-        file_system.glob_scan_max_depth = saved_glob_depth;
-        PermissionProfile::from_runtime_permissions(&file_system, NetworkSandboxPolicy::Restricted)
-    } else {
-        PermissionProfile::read_only()
-    };
-    let config_toml = toml::from_str(&format!(
-        r#"
-default_permissions = "dev"
-
-[permissions.dev.filesystem]
-":workspace_roots" = "write"
-{configured_filesystem}
-
-[permissions.dev.network]
-enabled = true
-"#,
-    ))?;
-    let config = Config::load_from_base_config_with_overrides(
-        config_toml,
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            persisted_permission_profile: Some(saved),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-    let (file_system, network) = config
-        .permissions
-        .effective_permission_profile()
-        .to_runtime_permissions();
-    let cwd = cwd.path();
-    let denied_reads =
-        ReadDenyMatcher::try_new_for_local_paths(&file_system, cwd).map_err(anyhow::Error::msg)?;
-    assert_eq!(
-        (
-            file_system.can_read_local_path_with_cwd(cwd, cwd),
-            file_system.can_write_local_path_with_cwd(cwd, cwd),
-            file_system.can_read_local_path_with_cwd(codex_home.path(), cwd),
-            file_system.can_read_local_path_with_cwd(private.as_path(), cwd),
-            denied_reads
-                .is_some_and(|matcher| matcher.is_local_path_read_denied(&cwd.join("a/b/c/.env"))),
-            file_system.glob_scan_max_depth,
-            network,
-        ),
-        (
-            true,
-            false,
-            false,
-            !materialized,
-            materialized,
-            expected_glob_depth,
-            NetworkSandboxPolicy::Restricted
-        )
-    );
-    assert!(config.permissions.network.is_none());
-    Ok(())
-}
-
-#[tokio::test]
-async fn persisted_permissions_initialize_proxy_with_expandable_managed_allowlist()
--> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        "default_permissions = \":danger-full-access\"\n",
-    )?;
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .harness_overrides(ConfigOverrides {
-            persisted_permission_profile: Some(PermissionProfile::read_only()),
-            ..Default::default()
-        })
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                "[experimental_network]\nenabled = true\n[experimental_network.domains]\n'managed.example' = 'allow'\n",
-            ),
-        )
-        .build()
-        .await?;
-    assert_eq!(
-        (
-            config.permissions.permission_profile(),
-            config.permissions.active_permission_profile()
-        ),
-        (&PermissionProfile::read_only(), None),
-    );
-
-    let mut rules = codex_execpolicy::Policy::empty();
-    rules.add_network_rule(
-        "remembered.example",
-        codex_execpolicy::NetworkRuleProtocol::Https,
-        codex_execpolicy::Decision::Allow,
-        /*justification*/ None,
-    )?;
-    let spec = config
-        .permissions
-        .network
-        .as_ref()
-        .expect("managed proxy")
-        .with_exec_policy_network_rules(&rules)?;
-    let state = spec.build_state_with_audit_metadata(
-        Default::default(),
-        codex_utils_path_uri::Platform::native(),
-        codex_network_proxy::LocalBindingPolicy::DefaultFalse,
-    )?;
-    let proxy = codex_network_proxy::NetworkProxy::builder()
-        .state(Arc::new(state))
-        .managed_by_codex(/*managed_by_codex*/ false)
-        .build()
-        .await?;
-    proxy.add_allowed_domain("newly-approved.example").await?;
-    assert_eq!(
-        proxy.current_cfg().await?.allowed_domains(),
-        Some(vec![
-            "managed.example".to_string(),
-            "remembered.example".to_string(),
-            "newly-approved.example".to_string(),
-        ]),
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn persisted_permission_profile_id_wins_over_configured_default() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let config_toml = toml::from_str(
-        r#"
-default_permissions = ":read-only"
-
-[permissions.dev]
-extends = ":workspace"
-"#,
-    )
-    .expect("permission profile config should deserialize");
-
-    let config = Config::load_from_base_config_with_overrides(
-        config_toml,
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            persisted_permission_profile_id: Some("dev".to_string()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.permissions.active_permission_profile(),
-        Some(ActivePermissionProfile {
-            id: "dev".to_string(),
-            extends: Some(BUILT_IN_PERMISSION_PROFILE_WORKSPACE.to_string()),
-        })
-    );
-    assert!(
-        config
-            .permissions
-            .file_system_sandbox_policy()
-            .can_write_local_path_with_cwd(cwd.path(), cwd.path())
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn missing_persisted_permission_profile_id_requires_explicit_selection() -> std::io::Result<()>
-{
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let project_key = cwd.path().to_string_lossy().to_string();
-
-    for (configured_default, configured_sandbox) in [
-        (
-            Some(BUILT_IN_PERMISSION_PROFILE_DANGER_FULL_ACCESS.to_string()),
-            None,
-        ),
-        (None, Some(SandboxMode::WorkspaceWrite)),
-    ] {
-        let error = Config::load_from_base_config_with_overrides(
-            ConfigToml {
-                default_permissions: configured_default,
-                sandbox_mode: configured_sandbox,
-                projects: Some(HashMap::from([(
-                    project_key.clone(),
-                    ProjectConfig {
-                        trust_level: Some(TrustLevel::Trusted),
-                    },
-                )])),
-                ..Default::default()
-            },
-            ConfigOverrides {
-                cwd: Some(cwd.path().to_path_buf()),
-                persisted_permission_profile_id: Some("removed-profile".to_string()),
-                ..Default::default()
-            },
-            codex_home.abs(),
-        )
-        .await
-        .expect_err("a missing saved profile must require an explicit selection");
-
-        assert_eq!(error.kind(), std::io::ErrorKind::InvalidInput);
-        assert!(
-            error
-                .to_string()
-                .contains("saved permission profile `removed-profile`")
-        );
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn invalid_persisted_permission_profile_requires_explicit_selection() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    for invalid_profile in [
-        "extends = \"removed-parent\"",
-        "extends = \":read-only\"\n\n[permissions.dev.filesystem]\nglob_scan_max_depth = 0",
-        "extends = \"base\"\n\n[permissions.base]\nextends = \"dev\"",
-    ] {
-        let config_toml = toml::from_str(&format!(
-            "default_permissions = \":danger-full-access\"\n\n[permissions.dev]\n{invalid_profile}"
-        ))
-        .expect("permission profile config should deserialize");
-
-        let error = Config::load_from_base_config_with_overrides(
-            config_toml,
-            ConfigOverrides {
-                cwd: Some(cwd.path().to_path_buf()),
-                persisted_permission_profile_id: Some("dev".to_string()),
-                ..Default::default()
-            },
-            codex_home.abs(),
-        )
-        .await
-        .expect_err("an invalid saved profile must require an explicit selection");
-
-        assert_eq!(error.kind(), std::io::ErrorKind::InvalidInput);
-        assert!(error.to_string().contains("saved permission profile `dev`"));
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn missing_explicit_default_permissions_remains_an_error() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-
-    let error = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            default_permissions: Some("removed-profile".to_string()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await
-    .expect_err("explicit missing profile should be rejected");
-
-    assert_eq!(error.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(
-        error.to_string(),
-        "default_permissions requires a `[permissions]` table"
-    );
-    Ok(())
-}
-
-#[test]
-fn permission_snapshot_setter_preserves_permission_constraints() {
-    let initial_profile = PermissionProfile::read_only();
-    let mut permissions = Permissions::from_approval_and_profile(
-        Constrained::allow_any(AskForApproval::Never),
-        Constrained::allow_only(initial_profile.clone()),
-    )
-    .expect("initial permissions should satisfy constraints");
-
-    let err = permissions
-        .set_permission_profile_from_session_snapshot(PermissionProfileSnapshot::active(
-            PermissionProfile::workspace_write(),
-            ActivePermissionProfile::new(BUILT_IN_PERMISSION_PROFILE_WORKSPACE),
-        ))
-        .expect_err("workspace profile should violate read-only constraint");
-
-    assert_eq!(permissions.permission_profile(), &initial_profile);
-    assert_eq!(permissions.active_permission_profile(), None);
-    assert!(
-        matches!(err, ConstraintError::InvalidValue { .. }),
-        "expected invalid value constraint error, got {err:?}"
-    );
-}
-
-#[tokio::test]
-async fn permission_profile_override_preserves_managed_unrestricted_filesystem()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let permission_profile = PermissionProfile::Managed {
-        file_system: ManagedFileSystemPermissions::Unrestricted,
-        network: NetworkSandboxPolicy::Restricted,
-    };
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            permission_profile: Some(permission_profile.clone()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.permissions.effective_permission_profile(),
-        permission_profile
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn managed_unrestricted_permission_profile_still_enables_network_requirements()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let permission_profile = PermissionProfile::Managed {
-        file_system: ManagedFileSystemPermissions::Unrestricted,
-        network: NetworkSandboxPolicy::Enabled,
-    };
-
-    let mut config = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            permission_profile: Some(permission_profile.clone()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.permissions.effective_permission_profile(),
-        permission_profile
-    );
-
-    let layers = config
-        .config_layer_stack
-        .all_layers_low_to_high()
-        .cloned()
-        .collect();
-    let mut requirements = config.config_layer_stack.requirements().clone();
-    requirements.network = Some(Sourced::new(
-        codex_config::NetworkConstraints {
-            enabled: Some(true),
-            ..Default::default()
-        },
-        RequirementSource::LegacyManagedConfigTomlFromMdm,
-    ));
-    let mut requirements_toml = config.config_layer_stack.requirements_toml().clone();
-    requirements_toml.network = Some(codex_config::NetworkRequirementsToml {
-        enabled: Some(true),
-        ..Default::default()
-    });
-    config.config_layer_stack = ConfigLayerStack::new(layers, requirements, requirements_toml)
-        .expect("config layer stack with network requirements");
-
-    assert!(config.managed_network_requirements_enabled());
-    Ok(())
-}
-
-#[tokio::test]
-async fn permission_profile_override_keeps_memories_root_read_only() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let permission_profile = PermissionProfile::from_runtime_permissions(
-        &FileSystemSandboxPolicy::restricted(vec![
-            FileSystemSandboxEntry {
-                path: FileSystemPath::Special {
-                    value: FileSystemSpecialPath::Root,
-                },
-                access: FileSystemAccessMode::Read,
-                missing_path_behavior: None,
-            },
-            FileSystemSandboxEntry {
-                path: FileSystemPath::Special {
-                    value: FileSystemSpecialPath::project_roots(/*subpath*/ None),
-                },
-                access: FileSystemAccessMode::Write,
-                missing_path_behavior: None,
-            },
-        ]),
-        NetworkSandboxPolicy::Restricted,
-    );
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            permission_profile: Some(permission_profile),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    let memories_root = codex_home.path().join("memories").abs();
-    assert!(
-        !config
-            .permissions
-            .file_system_sandbox_policy()
-            .can_write_local_path_with_cwd(memories_root.as_path(), cwd.path())
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn permission_profile_override_preserves_configured_network_policy_without_starting_proxy()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let permission_profile = PermissionProfile::Disabled;
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some("dev".to_string()),
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([(
-                    "dev".to_string(),
-                    PermissionProfileToml {
-                        credentials: None,
-                        description: None,
-                        extends: None,
-                        workspace_roots: None,
-                        filesystem: Some(FilesystemPermissionsToml {
-                            glob_scan_max_depth: None,
-                            entries: BTreeMap::from([(
-                                ":minimal".to_string(),
-                                FilesystemPermissionToml::Access(FileSystemAccessMode::Read),
-                            )]),
-                        }),
-                        network: Some(NetworkToml {
-                            enabled: Some(true),
-                            proxy_url: Some("http://127.0.0.1:43128".to_string()),
-                            enable_socks5: Some(false),
-                            allow_upstream_proxy: Some(false),
-                            domains: Some(NetworkDomainPermissionsToml {
-                                entries: BTreeMap::from([(
-                                    "openai.com".to_string(),
-                                    NetworkDomainPermissionToml::Allow,
-                                )]),
-                            }),
-                            ..Default::default()
-                        }),
-                    },
-                )]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            permission_profile: Some(permission_profile.clone()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-    assert!(
-        config.permissions.network.is_none(),
-        "profile network.enabled should not start the managed network proxy"
-    );
-    assert_eq!(
-        config.permissions.effective_permission_profile(),
-        permission_profile
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn workspace_root_glob_none_compiles_to_filesystem_pattern_entry() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let extra_root = TempDir::new()?;
-    tokio::fs::write(cwd.path().join(".git"), "gitdir: nowhere").await?;
-    tokio::fs::write(extra_root.path().join(".git"), "gitdir: nowhere").await?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some("dev".to_string()),
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([(
-                    "dev".to_string(),
-                    PermissionProfileToml {
-                        credentials: None,
-                        description: None,
-                        extends: None,
-                        workspace_roots: None,
-                        filesystem: Some(FilesystemPermissionsToml {
-                            glob_scan_max_depth: Some(2),
-                            entries: BTreeMap::from([(
-                                ":workspace_roots".to_string(),
-                                FilesystemPermissionToml::Scoped(BTreeMap::from([
-                                    (".".to_string(), FileSystemAccessMode::Write),
-                                    ("**/*.env".to_string(), FileSystemAccessMode::Deny),
-                                ])),
-                            )]),
-                        }),
-                        network: None,
-                    },
-                )]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            additional_writable_roots: vec![extra_root.path().to_path_buf()],
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config
-            .permissions
-            .file_system_sandbox_policy()
-            .glob_scan_max_depth,
-        Some(2)
-    );
-    for root in [cwd.path(), extra_root.path()] {
-        let expected_pattern = AbsolutePathBuf::resolve_path_against_base("**/*.env", root)
-            .to_string_lossy()
-            .into_owned();
-        assert!(
-            config
-                .permissions
-                .file_system_sandbox_policy()
-                .entries
-                .contains(&FileSystemSandboxEntry {
-                    path: FileSystemPath::GlobPattern {
-                        pattern: expected_pattern,
-                    },
-                    access: FileSystemAccessMode::Deny,
-                    missing_path_behavior: None,
-                })
-        );
-    }
-    assert!(
-        !config
-            .permissions
-            .file_system_sandbox_policy()
-            .entries
-            .iter()
-            .any(|entry| matches!(
-                &entry.path,
-                FileSystemPath::Special {
-                    value: FileSystemSpecialPath::ProjectRoots { subpath: Some(subpath) },
-                } if subpath == std::path::Path::new("**/*.env")
-            )),
-        "glob should compile to a filesystem pattern entry, not a literal filesystem entry"
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn permissions_profiles_require_default_permissions() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    std::fs::write(cwd.path().join(".git"), "gitdir: nowhere")?;
-
-    let err = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([(
-                    "dev".to_string(),
-                    PermissionProfileToml {
-                        credentials: None,
-                        description: None,
-                        extends: None,
-                        workspace_roots: None,
-                        filesystem: Some(FilesystemPermissionsToml {
-                            glob_scan_max_depth: None,
-                            entries: BTreeMap::from([(
-                                ":minimal".to_string(),
-                                FilesystemPermissionToml::Access(FileSystemAccessMode::Read),
-                            )]),
-                        }),
-                        network: None,
-                    },
-                )]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await
-    .expect_err("missing default_permissions should be rejected");
-
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(
-        err.to_string(),
-        "config defines `[permissions]` profiles but does not set `default_permissions`"
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn default_permissions_can_select_builtin_profile_without_permissions_table()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some(BUILT_IN_PERMISSION_PROFILE_WORKSPACE.to_string()),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert!(config.explicit_permission_profile_mode);
-    assert!(config.custom_permission_profiles.is_empty());
-    let policy = config.permissions.file_system_sandbox_policy();
-    assert_eq!(
-        config
-            .permissions
-            .active_permission_profile()
-            .as_ref()
-            .map(|active| active.id.as_str()),
-        Some(BUILT_IN_PERMISSION_PROFILE_WORKSPACE)
-    );
-    assert!(
-        policy.can_write_local_path_with_cwd(cwd.path(), cwd.path()),
-        "expected :workspace to allow writing the project root, policy: {policy:?}"
-    );
-    assert!(
-        !policy.can_write_local_path_with_cwd(&cwd.path().join(".git"), cwd.path()),
-        "expected :workspace to protect project metadata, policy: {policy:?}"
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn default_permissions_read_only_keeps_add_dir_read_only() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let extra_root = TempDir::new()?;
-    let extra_root = extra_root.path().abs();
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some(BUILT_IN_PERMISSION_PROFILE_READ_ONLY.to_string()),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            additional_writable_roots: vec![extra_root.to_path_buf()],
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    let policy = config.permissions.file_system_sandbox_policy();
-    assert!(
-        !policy.can_write_local_path_with_cwd(extra_root.as_path(), cwd.path()),
-        "expected :read-only to stay read-only for runtime workspace roots, policy: {policy:?}"
-    );
-    assert_eq!(
-        config.permissions.active_permission_profile(),
-        Some(ActivePermissionProfile::new(
-            BUILT_IN_PERMISSION_PROFILE_READ_ONLY,
-        ))
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn workspace_profile_applies_rules_to_runtime_and_profile_workspace_roots()
--> std::io::Result<()> {
-    let temp_dir = TempDir::new()?;
-    let codex_home = temp_dir.path().join("codex-home");
-    let cwd = temp_dir.path().join("frontend");
-    let runtime_root = temp_dir.path().join("backend");
-    let profile_root = temp_dir.path().join("shared");
-    for root in [&cwd, &runtime_root, &profile_root] {
-        std::fs::create_dir_all(root.join(".git"))?;
-        std::fs::create_dir_all(root.join(".codex"))?;
-    }
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some("dev".to_string()),
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([(
-                    "dev".to_string(),
-                    PermissionProfileToml {
-                        credentials: None,
-                        description: None,
-                        extends: None,
-                        workspace_roots: Some(WorkspaceRootsToml {
-                            entries: BTreeMap::from([(
-                                profile_root.to_string_lossy().into_owned(),
-                                true,
-                            )]),
-                        }),
-                        filesystem: Some(FilesystemPermissionsToml {
-                            glob_scan_max_depth: None,
-                            entries: BTreeMap::from([(
-                                ":workspace_roots".to_string(),
-                                FilesystemPermissionToml::Scoped(BTreeMap::from([
-                                    (".".to_string(), FileSystemAccessMode::Write),
-                                    (".git".to_string(), FileSystemAccessMode::Read),
-                                    (".codex".to_string(), FileSystemAccessMode::Read),
-                                ])),
-                            )]),
-                        }),
-                        network: None,
-                    },
-                )]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.clone()),
-            additional_writable_roots: vec![runtime_root.clone()],
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    let cwd_abs = cwd.abs();
-    let runtime_root_abs = runtime_root.abs();
-    let profile_root_abs = profile_root.abs();
-    assert_eq!(
-        config.workspace_roots,
-        vec![cwd_abs.clone(), runtime_root_abs.clone()]
-    );
-    assert_eq!(
-        config.permissions.workspace_roots(),
-        &[cwd_abs.clone(), runtime_root_abs.clone()]
-    );
-    assert_eq!(
-        config.effective_workspace_roots(),
-        vec![
-            PathUri::from_abs_path(&cwd_abs),
-            PathUri::from_abs_path(&runtime_root_abs),
-            PathUri::from_abs_path(&profile_root_abs),
-        ]
-    );
-
-    let policy = config.permissions.file_system_sandbox_policy();
-    for root in [cwd_abs, runtime_root_abs, profile_root_abs.clone()] {
-        assert!(
-            policy.can_write_local_path_with_cwd(root.as_path(), cwd.as_path()),
-            "expected workspace root to be writable, policy: {policy:?}"
-        );
-        assert!(
-            !policy.can_write_local_path_with_cwd(&root.join(".git"), cwd.as_path()),
-            "expected .git carveout under {root:?}, policy: {policy:?}"
-        );
-        assert!(
-            !policy.can_write_local_path_with_cwd(&root.join(".codex"), cwd.as_path()),
-            "expected .codex carveout under {root:?}, policy: {policy:?}"
-        );
-    }
-    assert_eq!(
-        config.permissions.profile_workspace_roots(),
-        &[profile_root_abs.into()]
-    );
-    assert_eq!(
-        config.permissions.active_permission_profile(),
-        Some(ActivePermissionProfile::new("dev"))
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn explicit_builtin_workspace_profile_ignores_legacy_workspace_write_settings()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let extra_root = TempDir::new()?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some(BUILT_IN_PERMISSION_PROFILE_WORKSPACE.to_string()),
-            sandbox_workspace_write: Some(SandboxWorkspaceWrite {
-                writable_roots: vec![extra_root.path().abs()],
-                network_access: true,
-                exclude_tmpdir_env_var: true,
-                exclude_slash_tmp: true,
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    let policy = config.permissions.file_system_sandbox_policy();
-    assert_eq!(
-        config.permissions.network_sandbox_policy(),
-        NetworkSandboxPolicy::Restricted
-    );
-    assert!(
-        !policy.entries.iter().any(|entry| matches!(
-            &entry.path,
-            FileSystemPath::Path { path }
-                if path.to_abs_path().is_ok_and(|path| path.as_path() == extra_root.path())
-        )),
-        "explicit :workspace should not inherit sandbox_workspace_write roots as concrete grants, \
-         policy: {policy:?}"
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn default_permissions_profile_can_extend_builtin_workspace() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some("workspace-with-network".to_string()),
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([(
-                    "workspace-with-network".to_string(),
-                    PermissionProfileToml {
-                        credentials: None,
-                        description: None,
-                        extends: Some(BUILT_IN_PERMISSION_PROFILE_WORKSPACE.to_string()),
-                        workspace_roots: None,
-                        filesystem: Some(FilesystemPermissionsToml {
-                            glob_scan_max_depth: None,
-                            entries: BTreeMap::from([(
-                                ":tmpdir".to_string(),
-                                FilesystemPermissionToml::Access(FileSystemAccessMode::Read),
-                            )]),
-                        }),
-                        network: Some(NetworkToml {
-                            enabled: Some(true),
-                            ..Default::default()
-                        }),
-                    },
-                )]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    let policy = config.permissions.file_system_sandbox_policy();
-    assert!(
-        policy.can_write_local_path_with_cwd(cwd.path(), cwd.path()),
-        "expected profile extending :workspace to keep project-root writes, policy: {policy:?}"
-    );
-    assert!(
-        !policy.can_write_local_path_with_cwd(&cwd.path().join(".git"), cwd.path()),
-        "expected profile extending :workspace to keep metadata carveouts, policy: {policy:?}"
-    );
-    assert!(
-        policy.entries.iter().any(|entry| matches!(
-            entry,
-            FileSystemSandboxEntry {
-                path: FileSystemPath::Special {
-                    value: FileSystemSpecialPath::SlashTmp,
-                },
-                access: FileSystemAccessMode::Write,
-                missing_path_behavior: None,
-            }
-        )),
-        "expected profile extending :workspace to keep inherited :slash_tmp writes, policy: {policy:?}"
-    );
-    assert!(
-        policy.entries.iter().any(|entry| matches!(
-            entry,
-            FileSystemSandboxEntry {
-                path: FileSystemPath::Special {
-                    value: FileSystemSpecialPath::Tmpdir,
-                },
-                access: FileSystemAccessMode::Read,
-                missing_path_behavior: None,
-            }
-        )),
-        "expected child :tmpdir read entry to replace the inherited write entry, policy: {policy:?}"
-    );
-    assert!(
-        !policy.entries.iter().any(|entry| matches!(
-            entry,
-            FileSystemSandboxEntry {
-                path: FileSystemPath::Special {
-                    value: FileSystemSpecialPath::Tmpdir,
-                },
-                access: FileSystemAccessMode::Write,
-                missing_path_behavior: None,
-            }
-        )),
-        "expected inherited :tmpdir write entry to be removed, policy: {policy:?}"
-    );
-    assert_eq!(
-        config.permissions.network_sandbox_policy(),
-        NetworkSandboxPolicy::Enabled
-    );
-    assert_eq!(
-        config.permissions.active_permission_profile(),
-        Some(ActivePermissionProfile {
-            id: "workspace-with-network".to_string(),
-            extends: Some(BUILT_IN_PERMISSION_PROFILE_WORKSPACE.to_string()),
-        })
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn default_permissions_profile_can_extend_builtin_read_only() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some("read-only-with-network".to_string()),
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([(
-                    "read-only-with-network".to_string(),
-                    PermissionProfileToml {
-                        credentials: None,
-                        description: None,
-                        extends: Some(BUILT_IN_PERMISSION_PROFILE_READ_ONLY.to_string()),
-                        workspace_roots: None,
-                        filesystem: None,
-                        network: Some(NetworkToml {
-                            enabled: Some(true),
-                            ..Default::default()
-                        }),
-                    },
-                )]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    let policy = config.permissions.file_system_sandbox_policy();
-    assert!(
-        policy.can_read_local_path_with_cwd(cwd.path(), cwd.path()),
-        "expected profile extending :read-only to keep read access, policy: {policy:?}"
-    );
-    assert!(
-        !policy.can_write_local_path_with_cwd(cwd.path(), cwd.path()),
-        "expected profile extending :read-only to stay non-writable, policy: {policy:?}"
-    );
-    assert_eq!(
-        config.permissions.network_sandbox_policy(),
-        NetworkSandboxPolicy::Enabled
-    );
-    assert_eq!(
-        config.permissions.active_permission_profile(),
-        Some(ActivePermissionProfile {
-            id: "read-only-with-network".to_string(),
-            extends: Some(BUILT_IN_PERMISSION_PROFILE_READ_ONLY.to_string()),
-        })
-    );
-    Ok(())
-}
-
-#[test_case::test_case(false; "legacy")]
-#[test_case::test_case(true; "prefer_mxc")]
-#[tokio::test]
-async fn empty_config_defaults_to_builtin_profile_for_trusted_project(
-    prefer_mxc: bool,
-) -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let project_key = cwd.path().to_string_lossy().to_string();
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            features: Some(FeaturesToml::from(BTreeMap::from([(
-                "prefer_mxc".to_string(),
-                prefer_mxc,
-            )]))),
-            projects: Some(HashMap::from([(
-                project_key,
-                ProjectConfig {
-                    trust_level: Some(TrustLevel::Trusted),
-                },
-            )])),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    let mxc_selected = prefer_mxc && codex_sandboxing::windows_mxc_available();
-    let policy = config.permissions.file_system_sandbox_policy();
-    assert_eq!(
-        config
-            .permissions
-            .active_permission_profile()
-            .as_ref()
-            .map(|active| active.id.as_str()),
-        Some(if cfg!(target_os = "windows") && !mxc_selected {
-            BUILT_IN_PERMISSION_PROFILE_READ_ONLY
-        } else {
-            BUILT_IN_PERMISSION_PROFILE_WORKSPACE
-        })
-    );
-    if cfg!(target_os = "windows") && !mxc_selected {
-        assert!(
-            !policy.can_write_local_path_with_cwd(cwd.path(), cwd.path()),
-            "expected trusted project fallback to stay read-only without Windows sandbox support, policy: {policy:?}"
-        );
-    } else {
-        assert!(
-            policy.can_write_local_path_with_cwd(cwd.path(), cwd.path()),
-            "expected trusted project fallback to use :workspace, policy: {policy:?}"
-        );
-        assert!(
-            !policy.can_write_local_path_with_cwd(&cwd.path().join(".codex"), cwd.path()),
-            "expected :workspace metadata carveouts, policy: {policy:?}"
-        );
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn empty_config_defaults_to_builtin_profile_for_untrusted_project() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let project_key = cwd.path().to_string_lossy().to_string();
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            projects: Some(HashMap::from([(
-                project_key,
-                ProjectConfig {
-                    trust_level: Some(TrustLevel::Untrusted),
-                },
-            )])),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    let policy = config.permissions.file_system_sandbox_policy();
-    assert_eq!(
-        config
-            .permissions
-            .active_permission_profile()
-            .as_ref()
-            .map(|active| active.id.as_str()),
-        Some(if cfg!(target_os = "windows") {
-            BUILT_IN_PERMISSION_PROFILE_READ_ONLY
-        } else {
-            BUILT_IN_PERMISSION_PROFILE_WORKSPACE
-        })
-    );
-    assert!(
-        policy.can_read_local_path_with_cwd(cwd.path(), cwd.path()),
-        "expected untrusted project fallback to allow reads, policy: {policy:?}"
-    );
-    if cfg!(target_os = "windows") {
-        assert!(
-            !policy.can_write_local_path_with_cwd(cwd.path(), cwd.path()),
-            "expected untrusted project fallback to stay read-only without Windows sandbox support, policy: {policy:?}"
-        );
-    } else {
-        assert!(
-            policy.can_write_local_path_with_cwd(cwd.path(), cwd.path()),
-            "expected untrusted project fallback to use :workspace, policy: {policy:?}"
-        );
-        assert!(
-            !policy.can_write_local_path_with_cwd(&cwd.path().join(".codex"), cwd.path()),
-            "expected :workspace metadata carveouts, policy: {policy:?}"
-        );
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn implicit_builtin_workspace_profile_preserves_sandbox_workspace_write_settings()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let extra_root = TempDir::new()?;
-    let extra_root = extra_root.path().abs();
-    let project_key = cwd.path().to_string_lossy().to_string();
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            projects: Some(HashMap::from([(
-                project_key,
-                ProjectConfig {
-                    trust_level: Some(TrustLevel::Trusted),
-                },
-            )])),
-            sandbox_workspace_write: Some(SandboxWorkspaceWrite {
-                writable_roots: vec![extra_root.clone()],
-                network_access: true,
-                exclude_tmpdir_env_var: true,
-                exclude_slash_tmp: false,
-            }),
-            windows: Some(WindowsToml {
-                sandbox: Some(WindowsSandboxModeToml::Elevated),
-                ..Default::default()
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    let policy = config.permissions.file_system_sandbox_policy();
-    assert!(
-        policy.can_write_local_path_with_cwd(extra_root.as_path(), cwd.path()),
-        "expected implicit :workspace to preserve sandbox_workspace_write.writable_roots, policy: {policy:?}"
-    );
-    assert_eq!(
-        config.permissions.network_sandbox_policy(),
-        NetworkSandboxPolicy::Enabled
-    );
-    assert_eq!(
-        config.permissions.active_permission_profile(),
-        None,
-        "implicit :workspace cannot be faithfully re-selected when it includes \
-         legacy sandbox_workspace_write settings"
-    );
-    assert_eq!(
-        policy
-            .entries
-            .into_iter()
-            .filter(|entry| matches!(
-                &entry.path,
-                FileSystemPath::Special {
-                    value: FileSystemSpecialPath::Tmpdir | FileSystemSpecialPath::SlashTmp
-                }
-            ))
-            .collect::<Vec<_>>(),
-        vec![FileSystemSandboxEntry::new(
-            FileSystemPath::Special {
-                value: FileSystemSpecialPath::SlashTmp
-            },
-            FileSystemAccessMode::Write,
-        )]
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn implicit_builtin_workspace_profile_preserves_add_dir_metadata_carveouts()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let extra_root = TempDir::new()?;
-    for subpath in [".git", ".agents", ".codex", ".aws"] {
-        std::fs::create_dir_all(extra_root.path().join(subpath))?;
-    }
-    let project_key = cwd.path().to_string_lossy().to_string();
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            projects: Some(HashMap::from([(
-                project_key,
-                ProjectConfig {
-                    trust_level: Some(TrustLevel::Trusted),
-                },
-            )])),
-            windows: Some(WindowsToml {
-                sandbox: Some(WindowsSandboxModeToml::Elevated),
-                ..Default::default()
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            additional_writable_roots: vec![extra_root.path().to_path_buf()],
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    let policy = config.permissions.file_system_sandbox_policy();
-    let extra_root = extra_root.path().abs();
-    assert!(
-        policy.can_write_local_path_with_cwd(extra_root.as_path(), cwd.path()),
-        "expected implicit :workspace to preserve additional writable roots, policy: {policy:?}"
-    );
-    for subpath in [".git", ".agents", ".codex", ".aws"] {
-        assert!(
-            !policy.can_write_local_path_with_cwd(&extra_root.join(subpath), cwd.path()),
-            "expected implicit :workspace to preserve legacy metadata carveout for {subpath}, \
-             policy: {policy:?}"
-        );
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn empty_config_defaults_to_builtin_read_only_without_trust_decision() -> std::io::Result<()>
-{
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    let policy = config.permissions.file_system_sandbox_policy();
-    assert!(
-        policy.can_read_local_path_with_cwd(cwd.path(), cwd.path()),
-        "expected :read-only to allow reads, policy: {policy:?}"
-    );
-    assert!(
-        !policy.can_write_local_path_with_cwd(cwd.path(), cwd.path()),
-        "expected :read-only to deny writes, policy: {policy:?}"
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn default_permissions_can_select_builtin_full_access_profile() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some(BUILT_IN_PERMISSION_PROFILE_DANGER_FULL_ACCESS.to_string()),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.permissions.effective_permission_profile(),
-        PermissionProfile::Disabled
-    );
-    assert_eq!(
-        config
-            .permissions
-            .active_permission_profile()
-            .as_ref()
-            .map(|active| active.id.as_str()),
-        Some(BUILT_IN_PERMISSION_PROFILE_DANGER_FULL_ACCESS)
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn legacy_danger_no_sandbox_is_rejected() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-
-    let err = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some(":danger-no-sandbox".to_string()),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await
-    .expect_err("legacy full-access alias should be rejected");
-
-    assert_eq!(
-        err.to_string(),
-        "default_permissions refers to unknown built-in profile `:danger-no-sandbox`"
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn user_defined_permission_profile_names_cannot_use_builtin_prefix() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-
-    let err = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some(":custom".to_string()),
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([(
-                    ":custom".to_string(),
-                    PermissionProfileToml::default(),
-                )]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await
-    .expect_err("reserved profile name should be rejected");
-
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(
-        err.to_string(),
-        "permissions profile `:custom` uses a reserved built-in profile prefix"
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn unknown_builtin_permission_profile_name_is_rejected() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-
-    let err = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some(":unknown".to_string()),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await
-    .expect_err("unknown built-in profile name should be rejected");
-
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(
-        err.to_string(),
-        "default_permissions refers to unknown built-in profile `:unknown`"
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn permissions_profiles_allow_direct_write_roots_outside_workspace_root()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    std::fs::write(cwd.path().join(".git"), "gitdir: nowhere")?;
-    let external_write_dir = TempDir::new()?;
-    let external_write_path =
-        AbsolutePathBuf::from_absolute_path(std::fs::canonicalize(external_write_dir.path())?)?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some("dev".to_string()),
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([(
-                    "dev".to_string(),
-                    PermissionProfileToml {
-                        credentials: None,
-                        description: Some("Workspace access.".to_string()),
-                        extends: None,
-                        workspace_roots: None,
-                        filesystem: Some(FilesystemPermissionsToml {
-                            glob_scan_max_depth: None,
-                            entries: BTreeMap::from([(
-                                external_write_path.to_string_lossy().into_owned(),
-                                FilesystemPermissionToml::Access(FileSystemAccessMode::Write),
-                            )]),
-                        }),
-                        network: None,
-                    },
-                )]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.custom_permission_profiles,
-        vec![PermissionProfileCatalogEntry {
-            id: "dev".to_string(),
-            description: Some("Workspace access.".to_string()),
-            allowed: true,
-        }]
-    );
-    assert!(
-        config
-            .permissions
-            .file_system_sandbox_policy()
-            .can_write_local_path_with_cwd(external_write_path.as_path(), cwd.path())
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn permissions_profiles_reject_nested_entries_for_non_workspace_roots() -> std::io::Result<()>
-{
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    std::fs::write(cwd.path().join(".git"), "gitdir: nowhere")?;
-
-    let err = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some("dev".to_string()),
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([(
-                    "dev".to_string(),
-                    PermissionProfileToml {
-                        credentials: None,
-                        description: None,
-                        extends: None,
-                        workspace_roots: None,
-                        filesystem: Some(FilesystemPermissionsToml {
-                            glob_scan_max_depth: None,
-                            entries: BTreeMap::from([(
-                                ":minimal".to_string(),
-                                FilesystemPermissionToml::Scoped(BTreeMap::from([(
-                                    "docs".to_string(),
-                                    FileSystemAccessMode::Read,
-                                )])),
-                            )]),
-                        }),
-                        network: None,
-                    },
-                )]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await
-    .expect_err("nested entries outside :workspace_roots should be rejected");
-
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(
-        err.to_string(),
-        "filesystem path `:minimal` does not support nested entries"
-    );
-    Ok(())
-}
-
-async fn load_workspace_permission_profile(
-    profile: PermissionProfileToml,
-) -> std::io::Result<Config> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    std::fs::write(cwd.path().join(".git"), "gitdir: nowhere")?;
-
-    Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some("dev".to_string()),
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([("dev".to_string(), profile)]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await
-}
-
-#[tokio::test]
-async fn permissions_profiles_allow_unknown_special_paths() -> std::io::Result<()> {
-    let config = load_workspace_permission_profile(PermissionProfileToml {
-        credentials: None,
-        description: None,
-        extends: None,
-        workspace_roots: None,
-        filesystem: Some(FilesystemPermissionsToml {
-            glob_scan_max_depth: None,
-            entries: BTreeMap::from([(
-                ":future_special_path".to_string(),
-                FilesystemPermissionToml::Access(FileSystemAccessMode::Read),
-            )]),
-        }),
-        network: None,
-    })
-    .await?;
-
-    assert_eq!(
-        config.permissions.file_system_sandbox_policy(),
-        FileSystemSandboxPolicy::restricted(vec![FileSystemSandboxEntry {
-            path: FileSystemPath::Special {
-                value: FileSystemSpecialPath::unknown(
-                    ":future_special_path",
-                    /*subpath*/ None
-                ),
-            },
-            access: FileSystemAccessMode::Read,
-            missing_path_behavior: None,
-        }]),
-    );
-    assert!(
-        config.startup_warnings.iter().any(|warning| warning.contains(
-            "Configured filesystem path `:future_special_path` is not recognized by this version of Codex and will be ignored."
-        )),
-        "{:?}",
-        config.startup_warnings
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn permissions_profiles_allow_unknown_special_paths_with_nested_entries()
--> std::io::Result<()> {
-    let config = load_workspace_permission_profile(PermissionProfileToml {
-        credentials: None,
-        description: None,
-        extends: None,
-        workspace_roots: None,
-        filesystem: Some(FilesystemPermissionsToml {
-            glob_scan_max_depth: None,
-            entries: BTreeMap::from([(
-                ":future_special_path".to_string(),
-                FilesystemPermissionToml::Scoped(BTreeMap::from([(
-                    "docs".to_string(),
-                    FileSystemAccessMode::Read,
-                )])),
-            )]),
-        }),
-        network: None,
-    })
-    .await?;
-
-    assert_eq!(
-        config.permissions.file_system_sandbox_policy(),
-        FileSystemSandboxPolicy::restricted(vec![FileSystemSandboxEntry {
-            path: FileSystemPath::Special {
-                value: FileSystemSpecialPath::unknown(":future_special_path", Some("docs".into())),
-            },
-            access: FileSystemAccessMode::Read,
-            missing_path_behavior: None,
-        }]),
-    );
-    assert!(
-        config.startup_warnings.iter().any(|warning| warning.contains(
-            "Configured filesystem path `:future_special_path` with nested entry `docs` is not recognized by this version of Codex and will be ignored."
-        )),
-        "{:?}",
-        config.startup_warnings
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn permissions_profiles_allow_missing_filesystem_with_warning() -> std::io::Result<()> {
-    let config = load_workspace_permission_profile(PermissionProfileToml {
-        credentials: None,
-        description: None,
-        extends: None,
-        workspace_roots: None,
-        filesystem: None,
-        network: None,
-    })
-    .await?;
-
-    assert_eq!(
-        config.permissions.file_system_sandbox_policy(),
-        FileSystemSandboxPolicy::restricted(Vec::new())
-    );
-    assert!(
-        config.startup_warnings.iter().any(|warning| warning.contains(
-            "Permissions profile `dev` does not define any recognized filesystem entries for this version of Codex."
-        )),
-        "{:?}",
-        config.startup_warnings
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn permissions_profiles_allow_empty_filesystem_with_warning() -> std::io::Result<()> {
-    let config = load_workspace_permission_profile(PermissionProfileToml {
-        credentials: None,
-        description: None,
-        extends: None,
-        workspace_roots: None,
-        filesystem: Some(FilesystemPermissionsToml {
-            glob_scan_max_depth: None,
-            entries: BTreeMap::new(),
-        }),
-        network: None,
-    })
-    .await?;
-
-    assert_eq!(
-        config.permissions.file_system_sandbox_policy(),
-        FileSystemSandboxPolicy::restricted(Vec::new())
-    );
-    assert!(
-        config.startup_warnings.iter().any(|warning| warning.contains(
-            "Permissions profile `dev` does not define any recognized filesystem entries for this version of Codex."
-        )),
-        "{:?}",
-        config.startup_warnings
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn permissions_profiles_reject_workspace_root_parent_traversal() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    std::fs::write(cwd.path().join(".git"), "gitdir: nowhere")?;
-
-    let err = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some("dev".to_string()),
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([(
-                    "dev".to_string(),
-                    PermissionProfileToml {
-                        credentials: None,
-                        description: None,
-                        extends: None,
-                        workspace_roots: None,
-                        filesystem: Some(FilesystemPermissionsToml {
-                            glob_scan_max_depth: None,
-                            entries: BTreeMap::from([(
-                                ":workspace_roots".to_string(),
-                                FilesystemPermissionToml::Scoped(BTreeMap::from([(
-                                    "../sibling".to_string(),
-                                    FileSystemAccessMode::Read,
-                                )])),
-                            )]),
-                        }),
-                        network: None,
-                    },
-                )]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await
-    .expect_err("parent traversal should be rejected for project root subpaths");
-
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(
-        err.to_string(),
-        "filesystem subpath `../sibling` must be a descendant path without `.` or `..` components"
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn permissions_profiles_allow_network_enablement() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    std::fs::write(cwd.path().join(".git"), "gitdir: nowhere")?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            default_permissions: Some("dev".to_string()),
-            permissions: Some(PermissionsToml {
-                entries: BTreeMap::from([(
-                    "dev".to_string(),
-                    PermissionProfileToml {
-                        credentials: None,
-                        description: None,
-                        extends: None,
-                        workspace_roots: None,
-                        filesystem: Some(FilesystemPermissionsToml {
-                            glob_scan_max_depth: None,
-                            entries: BTreeMap::from([(
-                                ":minimal".to_string(),
-                                FilesystemPermissionToml::Access(FileSystemAccessMode::Read),
-                            )]),
-                        }),
-                        network: Some(NetworkToml {
-                            enabled: Some(true),
-                            ..Default::default()
-                        }),
-                    },
-                )]),
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert!(
-        config.permissions.network_sandbox_policy().is_enabled(),
-        "expected network sandbox policy to be enabled",
-    );
-    Ok(())
-}
-
-#[test]
-fn tui_theme_deserializes_from_toml() {
-    let cfg = r#"
-[tui]
-theme = "dracula"
-"#;
-    let parsed = toml::from_str::<ConfigToml>(cfg).expect("TOML deserialization should succeed");
-    assert_eq!(
-        parsed.tui.as_ref().and_then(|t| t.theme.as_deref()),
-        Some("dracula"),
-    );
-}
-
-#[test]
-fn tui_session_picker_view_deserializes_from_toml() {
-    let cfg = r#"
-[tui]
-session_picker_view = "dense"
-"#;
-    let parsed = toml::from_str::<ConfigToml>(cfg).expect("TOML deserialization should succeed");
-    assert_eq!(
-        parsed.tui.as_ref().and_then(|t| t.session_picker_view),
-        Some(SessionPickerViewMode::Dense),
-    );
-}
-
-#[test]
-fn tui_resume_cwd_deserializes_from_toml() {
-    let cfg = r#"
-[tui]
-resume_cwd = "current"
-"#;
-    let parsed = toml::from_str::<ConfigToml>(cfg).expect("TOML deserialization should succeed");
-    assert_eq!(
-        parsed.tui.as_ref().and_then(|t| t.resume_cwd),
-        Some(ResumeCwdMode::Current),
-    );
-}
-
-#[test]
-fn tui_pet_deserializes_from_toml() {
-    let cfg = r#"
-[tui]
-pet = "chefito"
-"#;
-    let parsed = toml::from_str::<ConfigToml>(cfg).expect("TOML deserialization should succeed");
-    assert_eq!(
-        parsed.tui.as_ref().and_then(|t| t.pet.as_deref()),
-        Some("chefito"),
-    );
-}
-
-#[test]
-fn tui_pet_anchor_deserializes_from_toml() {
-    let cfg = r#"
-[tui]
-pet_anchor = "screen-bottom"
-"#;
-    let parsed = toml::from_str::<ConfigToml>(cfg).expect("TOML deserialization should succeed");
-    assert_eq!(
-        parsed.tui.as_ref().map(|t| t.pet_anchor),
-        Some(TuiPetAnchor::ScreenBottom),
-    );
-}
-
-#[test]
-fn tui_pet_anchor_rejects_unknown_value() {
-    let cfg = r#"
-[tui]
-pet_anchor = "bottom"
-"#;
-    let err = toml::from_str::<ConfigToml>(cfg).expect_err("reject unknown pet anchor");
-    let err = err.to_string();
-    assert!(
-        err.contains("unknown variant `bottom`")
-            && err.contains("composer")
-            && err.contains("screen-bottom"),
-        "unexpected error: {err}"
-    );
-}
-
-#[test]
-fn tui_config_missing_notifications_field_defaults_to_enabled() {
-    let cfg = r#"
-[tui]
-"#;
-
-    let parsed =
-        toml::from_str::<ConfigToml>(cfg).expect("TUI config without notifications should succeed");
-    let tui = parsed.tui.expect("config should include tui section");
-
-    assert_eq!(
-        tui,
-        Tui {
-            default_hosts: Default::default(),
-            default_cloud_environments: Default::default(),
-            notification_settings: TuiNotificationSettings::default(),
-            animations: true,
-            screen_reader_detection_done: None,
-            effects: Default::default(),
-            rendering: Default::default(),
-            show_tooltips: true,
-            show_server_version_notice: true,
-            auto_recap: true,
-            disable_paste_burst: None,
-            vim_mode_default: false,
-            question_esc_back: true,
-            raw_output_mode: false,
-            fullscreen_transcript: true,
-            collapse_turn_details: true,
-            sidebar_width_percent: None,
-            mouse_scroll_speed: None,
-            copy_on_select: Default::default(),
-            copy_on_select_clear_selection: false,
-            right_click_paste: Default::default(),
-            alternate_screen: AltScreenMode::Auto,
-            status_line: None,
-            status_line_provider: None,
-            status_line_use_colors: true,
-            terminal_title: None,
-            theme: None,
-            pet: None,
-            pet_anchor: TuiPetAnchor::Composer,
-            session_picker_view: None,
-            agents_overview_grouping: Default::default(),
-            resume_cwd: None,
-            keymap: TuiKeymap::default(),
-            quick_dials: BTreeMap::new(),
-            model_availability_nux: ModelAvailabilityNuxConfig::default(),
-            terminal_resize_reflow_max_rows: None,
-        }
-    );
-}
-
-#[tokio::test]
-async fn runtime_config_resolves_disable_paste_burst() -> anyhow::Result<()> {
-    for (toml, expected) in [
-        ("", false),
-        ("disable_paste_burst = true", true),
-        ("disable_paste_burst = true\n[tui]", true),
-        ("[tui]\ndisable_paste_burst = true", true),
-        (
-            "disable_paste_burst = true\n[tui]\ndisable_paste_burst = false",
-            false,
-        ),
-        (
-            "disable_paste_burst = false\n[tui]\ndisable_paste_burst = true",
-            true,
-        ),
-    ] {
-        let config = Config::load_from_base_config_with_overrides(
-            toml::from_str(toml)?,
-            ConfigOverrides::default(),
-            tempdir()?.abs(),
-        )
-        .await?;
-
-        assert_eq!(config.disable_paste_burst, expected, "config: {toml}");
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn disable_paste_burst_preserves_layering_and_new_key_precedence() -> anyhow::Result<()> {
-    for (toml, key, value, expected) in [
-        (
-            "disable_paste_burst = true",
-            "disable_paste_burst",
-            false,
-            false,
-        ),
-        (
-            "disable_paste_burst = true",
-            "tui.disable_paste_burst",
-            false,
-            false,
-        ),
-        (
-            "[tui]\ndisable_paste_burst = true",
-            "tui.disable_paste_burst",
-            false,
-            false,
-        ),
-        (
-            "[tui]\ndisable_paste_burst = true",
-            "disable_paste_burst",
-            false,
-            true,
-        ),
-        (
-            "[tui]\ndisable_paste_burst = false",
-            "disable_paste_burst",
-            true,
-            false,
-        ),
-    ] {
-        let codex_home = TempDir::new()?;
-        std::fs::write(codex_home.path().join(CONFIG_TOML_FILE), toml)?;
-        let config = ConfigBuilder::without_managed_config_for_tests()
-            .codex_home(codex_home.path().to_path_buf())
-            .fallback_cwd(Some(codex_home.path().to_path_buf()))
-            .cli_overrides(vec![(key.to_string(), TomlValue::Boolean(value))])
-            .build()
-            .await?;
-
-        assert_eq!(
-            config.disable_paste_burst, expected,
-            "config: {toml}, override: {key}={value}"
-        );
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn runtime_config_resolves_terminal_resize_reflow_defaults_and_overrides() {
-    let cfg = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        ConfigOverrides::default(),
-        tempdir().expect("tempdir").abs(),
-    )
-    .await
-    .expect("load default config");
-
-    assert_eq!(
-        cfg.terminal_resize_reflow,
-        TerminalResizeReflowConfig::default()
-    );
-    assert_eq!(
-        cfg.terminal_resize_reflow.max_rows,
-        TerminalResizeReflowMaxRows::Auto
-    );
-
-    let cfg = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            tui: Some(Tui {
-                terminal_resize_reflow_max_rows: Some(9000),
-                ..Default::default()
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides::default(),
-        tempdir().expect("tempdir").abs(),
-    )
-    .await
-    .expect("load overridden config");
-
-    assert_eq!(
-        cfg.terminal_resize_reflow.max_rows,
-        TerminalResizeReflowMaxRows::Limit(9000)
-    );
-
-    let cfg = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            tui: Some(Tui {
-                terminal_resize_reflow_max_rows: Some(0),
-                ..Default::default()
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides::default(),
-        tempdir().expect("tempdir").abs(),
-    )
-    .await
-    .expect("load config with disabled resize reflow limits");
-
-    assert_eq!(
-        cfg.terminal_resize_reflow.max_rows,
-        TerminalResizeReflowMaxRows::Disabled
-    );
-}
-
-#[tokio::test]
-async fn forced_chatgpt_workspace_id_empty_values_disable_runtime_restriction()
--> std::io::Result<()> {
-    let cases: Vec<(&str, &str, Option<Vec<&str>>)> = vec![
-        ("unset", "", None),
-        ("empty string", r#"forced_chatgpt_workspace_id = """#, None),
-        (
-            "whitespace string",
-            r#"forced_chatgpt_workspace_id = "   ""#,
-            None,
-        ),
-        ("empty list", r#"forced_chatgpt_workspace_id = []"#, None),
-        (
-            "blank list entries",
-            r#"forced_chatgpt_workspace_id = ["", "  "]"#,
-            None,
-        ),
-        (
-            "mixed list entries",
-            r#"forced_chatgpt_workspace_id = ["", " 123e4567-e89b-42d3-a456-426614174000 ", "123e4567-e89b-42d3-a456-426614174001"]"#,
-            Some(vec![
-                "123e4567-e89b-42d3-a456-426614174000",
-                "123e4567-e89b-42d3-a456-426614174001",
-            ]),
-        ),
-    ];
-
-    for (name, toml, expected) in cases {
-        let cfg_toml: ConfigToml = toml::from_str(toml)
-            .unwrap_or_else(|err| panic!("{name} should parse forced_chatgpt_workspace_id: {err}"));
-        let config = Config::load_from_base_config_with_overrides(
-            cfg_toml,
-            ConfigOverrides::default(),
-            tempdir().expect("tempdir").abs(),
-        )
-        .await?;
-
-        let expected = expected.map(|values| {
-            values
-                .into_iter()
-                .map(ToString::to_string)
-                .collect::<Vec<_>>()
-        });
-        assert_eq!(config.forced_chatgpt_workspace_id, expected, "{name}");
-    }
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn legacy_remote_thread_store_endpoint_is_rejected() {
-    let cfg: ConfigToml =
-        toml::from_str(r#"experimental_thread_store_endpoint = "https://example.com""#)
-            .expect("legacy remote thread-store endpoint should still deserialize");
-
-    let err = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        tempdir().expect("tempdir").abs(),
-    )
-    .await
-    .expect_err("legacy remote thread-store endpoint should be rejected at load time");
-
-    assert!(
-        err.to_string()
-            .contains("experimental_thread_store_endpoint")
-    );
-    assert!(err.to_string().contains("no longer supported"));
-}
-
-#[tokio::test]
-async fn runtime_config_resolves_session_picker_view_default_and_override() {
-    let cfg = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        ConfigOverrides::default(),
-        tempdir().expect("tempdir").abs(),
-    )
-    .await
-    .expect("load default config");
-
-    assert_eq!(cfg.tui_session_picker_view, SessionPickerViewMode::Dense);
-
-    let cfg = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            tui: Some(Tui {
-                session_picker_view: Some(SessionPickerViewMode::Comfortable),
-                ..Default::default()
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides::default(),
-        tempdir().expect("tempdir").abs(),
-    )
-    .await
-    .expect("load root override config");
-
-    assert_eq!(
-        cfg.tui_session_picker_view,
-        SessionPickerViewMode::Comfortable
-    );
-}
-
-#[tokio::test]
-async fn runtime_config_resolves_resume_cwd_default_and_override() {
-    let cfg = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        ConfigOverrides::default(),
-        tempdir().expect("tempdir").abs(),
-    )
-    .await
-    .expect("load default config");
-
-    assert_eq!(cfg.tui_resume_cwd, None);
-
-    let cfg = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            tui: Some(Tui {
-                resume_cwd: Some(ResumeCwdMode::Session),
-                ..Default::default()
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides::default(),
-        tempdir().expect("tempdir").abs(),
-    )
-    .await
-    .expect("load root override config");
-
-    assert_eq!(cfg.tui_resume_cwd, Some(ResumeCwdMode::Session));
-}
-
-#[tokio::test]
-async fn test_sandbox_config_parsing() {
-    let sandbox_full_access = r#"
-sandbox_mode = "danger-full-access"
-
-[sandbox_workspace_write]
-network_access = false  # This should be ignored.
-"#;
-    let sandbox_full_access_cfg = toml::from_str::<ConfigToml>(sandbox_full_access)
-        .expect("TOML deserialization should succeed");
-    let sandbox_mode_override = None;
-    let resolution = derive_legacy_sandbox_policy_for_test(
-        &sandbox_full_access_cfg,
-        sandbox_mode_override,
-        WindowsSandboxLevel::Disabled,
-        /*active_project*/ None,
-        /*permission_profile_constraint*/ None,
-    )
-    .await;
-    assert_eq!(resolution, SandboxPolicy::DangerFullAccess);
-
-    let sandbox_read_only = r#"
-sandbox_mode = "read-only"
-
-[sandbox_workspace_write]
-network_access = true  # This should be ignored.
-"#;
-
-    let sandbox_read_only_cfg = toml::from_str::<ConfigToml>(sandbox_read_only)
-        .expect("TOML deserialization should succeed");
-    let sandbox_mode_override = None;
-    let resolution = derive_legacy_sandbox_policy_for_test(
-        &sandbox_read_only_cfg,
-        sandbox_mode_override,
-        WindowsSandboxLevel::Disabled,
-        /*active_project*/ None,
-        /*permission_profile_constraint*/ None,
-    )
-    .await;
-    assert_eq!(resolution, SandboxPolicy::new_read_only_policy());
-
-    let writable_root = test_absolute_path("/my/workspace");
-    let sandbox_workspace_write = format!(
-        r#"
-sandbox_mode = "workspace-write"
-
-[sandbox_workspace_write]
-writable_roots = [
-    {},
-]
-exclude_tmpdir_env_var = true
-exclude_slash_tmp = true
-
-[projects."/tmp/test"]
-trust_level = "trusted"
-"#,
-        serde_json::json!(writable_root)
-    );
-
-    let sandbox_workspace_write_cfg = toml::from_str::<ConfigToml>(&sandbox_workspace_write)
-        .expect("TOML deserialization should succeed");
-    let sandbox_mode_override = None;
-    let resolution = derive_legacy_sandbox_policy_for_test(
-        &sandbox_workspace_write_cfg,
-        sandbox_mode_override,
-        WindowsSandboxLevel::Disabled,
-        /*active_project*/ None,
-        /*permission_profile_constraint*/ None,
-    )
-    .await;
-    if cfg!(target_os = "windows") {
-        assert_eq!(resolution, SandboxPolicy::new_read_only_policy());
-    } else {
-        assert_eq!(
-            resolution,
-            SandboxPolicy::WorkspaceWrite {
-                writable_roots: vec![writable_root.clone()],
-                network_access: false,
-                exclude_tmpdir_env_var: true,
-                exclude_slash_tmp: true,
-            }
-        );
-    }
-
-    let sandbox_workspace_write = format!(
-        r#"
-sandbox_mode = "workspace-write"
-
-[sandbox_workspace_write]
-writable_roots = [
-    {},
-]
-exclude_tmpdir_env_var = true
-exclude_slash_tmp = true
-"#,
-        serde_json::json!(writable_root)
-    );
-
-    let sandbox_workspace_write_cfg = toml::from_str::<ConfigToml>(&sandbox_workspace_write)
-        .expect("TOML deserialization should succeed");
-    let sandbox_mode_override = None;
-    let resolution = derive_legacy_sandbox_policy_for_test(
-        &sandbox_workspace_write_cfg,
-        sandbox_mode_override,
-        WindowsSandboxLevel::Disabled,
-        /*active_project*/ None,
-        /*permission_profile_constraint*/ None,
-    )
-    .await;
-    if cfg!(target_os = "windows") {
-        assert_eq!(resolution, SandboxPolicy::new_read_only_policy());
-    } else {
-        assert_eq!(
-            resolution,
-            SandboxPolicy::WorkspaceWrite {
-                writable_roots: vec![writable_root],
-                network_access: false,
-                exclude_tmpdir_env_var: true,
-                exclude_slash_tmp: true,
-            }
-        );
-    }
-}
-
-#[tokio::test]
-async fn legacy_sandbox_mode_builds_profiles_with_compatible_projection() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let extra_root = test_absolute_path("/tmp/legacy-extra-root");
-    let cases = vec![
-        (
-            "danger-full-access".to_string(),
-            r#"sandbox_mode = "danger-full-access"
-"#
-            .to_string(),
-        ),
-        (
-            "read-only".to_string(),
-            r#"sandbox_mode = "read-only"
-"#
-            .to_string(),
-        ),
-        (
-            "workspace-write".to_string(),
-            format!(
-                r#"sandbox_mode = "workspace-write"
-
-[sandbox_workspace_write]
-writable_roots = [{}]
-exclude_tmpdir_env_var = true
-exclude_slash_tmp = true
-"#,
-                serde_json::json!(extra_root)
-            ),
-        ),
-    ];
-
-    for (name, config_toml) in cases {
-        let cfg = toml::from_str::<ConfigToml>(&config_toml)
-            .unwrap_or_else(|err| panic!("case `{name}` should parse: {err}"));
-        let config = Config::load_from_base_config_with_overrides(
-            cfg,
-            ConfigOverrides {
-                cwd: Some(cwd.path().to_path_buf()),
-                ..Default::default()
-            },
-            codex_home.abs(),
-        )
-        .await?;
-
-        let sandbox_policy = config
-            .permissions
-            .effective_permission_profile()
-            .to_legacy_sandbox_policy(cwd.path())?;
-        let file_system_policy = config.permissions.file_system_sandbox_policy();
-        let network_policy = config.permissions.network_sandbox_policy();
-
-        assert_eq!(
-            network_policy,
-            NetworkSandboxPolicy::from(&sandbox_policy),
-            "case `{name}` should preserve network semantics from legacy config"
-        );
-        assert_eq!(
-            file_system_policy
-                .to_legacy_sandbox_policy(network_policy, cwd.path())
-                .unwrap_or_else(|err| panic!("case `{name}` should round-trip: {err}")),
-            sandbox_policy,
-            "case `{name}` should preserve its legacy compatibility projection"
-        );
-
-        match name.as_str() {
-            "danger-full-access" | "read-only" => {
-                assert_eq!(
-                    file_system_policy,
-                    FileSystemSandboxPolicy::from_legacy_sandbox_policy_for_cwd(
-                        &sandbox_policy,
-                        cwd.path()
-                    ),
-                    "case `{name}` should match the legacy filesystem projection exactly"
-                );
-            }
-            "workspace-write" => {
-                if cfg!(target_os = "windows") {
-                    assert_eq!(
-                        sandbox_policy,
-                        SandboxPolicy::new_read_only_policy(),
-                        "legacy workspace-write should keep the existing Windows downgrade when \
-                         the experimental Windows sandbox is disabled"
-                    );
-                    assert_eq!(
-                        file_system_policy,
-                        FileSystemSandboxPolicy::from_legacy_sandbox_policy_for_cwd(
-                            &sandbox_policy,
-                            cwd.path()
-                        ),
-                        "downgraded workspace-write should match the legacy read-only projection"
-                    );
-                    continue;
-                }
-                assert_eq!(
-                    config.permissions.workspace_roots(),
-                    &[cwd.abs(), extra_root.clone()]
-                );
-                assert!(
-                    file_system_policy
-                        .entries
-                        .contains(&FileSystemSandboxEntry {
-                            path: cwd.abs().into(),
-                            access: FileSystemAccessMode::Write,
-                            missing_path_behavior: None,
-                        })
-                );
-                assert!(
-                    file_system_policy
-                        .entries
-                        .contains(&FileSystemSandboxEntry {
-                            path: FileSystemPath::Path {
-                                path: extra_root.clone().into(),
-                            },
-                            access: FileSystemAccessMode::Write,
-                            missing_path_behavior: None,
-                        })
-                );
-                for subpath in [".git", ".agents", ".codex", ".aws"] {
-                    assert!(
-                        file_system_policy
-                            .entries
-                            .contains(&FileSystemSandboxEntry {
-                                path: FileSystemPath::Path {
-                                    path: AbsolutePathBuf::resolve_path_against_base(
-                                        subpath,
-                                        cwd.path()
-                                    )
-                                    .into(),
-                                },
-                                access: FileSystemAccessMode::Read,
-                                missing_path_behavior: Some(
-                                    codex_protocol::permissions::FileSystemSandboxEntryMissingPathBehavior::Skip,
-                                ),
-                            }),
-                        "case `{name}` should materialize `{subpath}` for the runtime workspace \
-                         root"
-                    );
-                }
-            }
-            _ => unreachable!("unexpected test case `{name}`"),
-        }
-    }
-
-    Ok(())
-}
-
-#[test]
-fn filter_mcp_servers_by_allowlist_enforces_identity_rules() {
-    const MISMATCHED_COMMAND_SERVER: &str = "mismatched-command-should-disable";
-    const MISMATCHED_URL_SERVER: &str = "mismatched-url-should-disable";
-    const MATCHED_COMMAND_SERVER: &str = "matched-command-should-allow";
-    const MATCHED_URL_SERVER: &str = "matched-url-should-allow";
-    const DIFFERENT_NAME_SERVER: &str = "different-name-should-disable";
-
-    const GOOD_CMD: &str = "good-cmd";
-    const GOOD_URL: &str = "https://example.com/good";
-
-    let mut servers = HashMap::from([
-        (MISMATCHED_COMMAND_SERVER.to_string(), stdio_mcp("docs-cmd")),
-        (
-            MISMATCHED_URL_SERVER.to_string(),
-            http_mcp("https://example.com/mcp"),
-        ),
-        (MATCHED_COMMAND_SERVER.to_string(), stdio_mcp(GOOD_CMD)),
-        (MATCHED_URL_SERVER.to_string(), http_mcp(GOOD_URL)),
-        (DIFFERENT_NAME_SERVER.to_string(), stdio_mcp("same-cmd")),
-    ]);
-    let source = RequirementSource::LegacyManagedConfigTomlFromMdm;
-    let requirements = Sourced::new(
-        BTreeMap::from([
-            (
-                MISMATCHED_URL_SERVER.to_string(),
-                McpServerRequirement::Identity {
-                    identity: McpServerIdentity::Url {
-                        url: "https://example.com/other".to_string(),
-                    },
-                },
-            ),
-            (
-                MISMATCHED_COMMAND_SERVER.to_string(),
-                McpServerRequirement::Identity {
-                    identity: McpServerIdentity::Command {
-                        command: "other-cmd".to_string(),
-                    },
-                },
-            ),
-            (
-                MATCHED_URL_SERVER.to_string(),
-                McpServerRequirement::Identity {
-                    identity: McpServerIdentity::Url {
-                        url: GOOD_URL.to_string(),
-                    },
-                },
-            ),
-            (
-                MATCHED_COMMAND_SERVER.to_string(),
-                McpServerRequirement::Identity {
-                    identity: McpServerIdentity::Command {
-                        command: GOOD_CMD.to_string(),
-                    },
-                },
-            ),
-        ]),
-        source.clone(),
-    );
-    filter_mcp_servers_by_requirements(&mut servers, Some(&requirements));
-
-    let reason = Some(McpServerDisabledReason::Requirements { source });
-    assert_eq!(
-        servers
-            .iter()
-            .map(|(name, server)| (
-                name.clone(),
-                (server.enabled, server.disabled_reason.clone())
-            ))
-            .collect::<HashMap<String, (bool, Option<McpServerDisabledReason>)>>(),
-        HashMap::from([
-            (MISMATCHED_URL_SERVER.to_string(), (false, reason.clone())),
-            (
-                MISMATCHED_COMMAND_SERVER.to_string(),
-                (false, reason.clone()),
-            ),
-            (MATCHED_URL_SERVER.to_string(), (true, None)),
-            (MATCHED_COMMAND_SERVER.to_string(), (true, None)),
-            (DIFFERENT_NAME_SERVER.to_string(), (false, reason)),
-        ])
-    );
-}
-
-#[test]
-fn filter_mcp_servers_by_allowlist_allows_all_when_unset() {
-    let mut servers = HashMap::from([
-        ("server-a".to_string(), stdio_mcp("cmd-a")),
-        ("server-b".to_string(), http_mcp("https://example.com/b")),
-    ]);
-
-    filter_mcp_servers_by_requirements(&mut servers, /*mcp_requirements*/ None);
-
-    assert_eq!(
-        servers
-            .iter()
-            .map(|(name, server)| (
-                name.clone(),
-                (server.enabled, server.disabled_reason.clone())
-            ))
-            .collect::<HashMap<String, (bool, Option<McpServerDisabledReason>)>>(),
-        HashMap::from([
-            ("server-a".to_string(), (true, None)),
-            ("server-b".to_string(), (true, None)),
-        ])
-    );
-}
-
-#[test]
-fn filter_mcp_servers_by_matchers_enforces_command_and_positional_args() {
-    let mut servers = HashMap::from([
-        (
-            "internal_mcp_proxy".to_string(),
-            stdio_mcp_with_args(
-                "company-cli",
-                &[
-                    "mcp",
-                    "proxy",
-                    "--server",
-                    "https://pricing.mcp.internal.example.com",
-                ],
-            ),
-        ),
-        (
-            "unlisted".to_string(),
-            stdio_mcp_with_args(
-                "company-cli",
-                &[
-                    "mcp",
-                    "proxy",
-                    "--server",
-                    "https://pricing.mcp.internal.example.com",
-                ],
-            ),
-        ),
-        (
-            "wrong-order".to_string(),
-            stdio_mcp_with_args(
-                "company-cli",
-                &[
-                    "proxy",
-                    "mcp",
-                    "--server",
-                    "https://pricing.mcp.internal.example.com",
-                ],
-            ),
-        ),
-        (
-            "trailing-arg".to_string(),
-            stdio_mcp_with_args(
-                "company-cli",
-                &[
-                    "mcp",
-                    "proxy",
-                    "--server",
-                    "https://pricing.mcp.internal.example.com",
-                    "--verbose",
-                ],
-            ),
-        ),
-        (
-            "wrong-host".to_string(),
-            stdio_mcp_with_args(
-                "company-cli",
-                &["mcp", "proxy", "--server", "https://mcp.example.com"],
-            ),
-        ),
-    ]);
-    let source = RequirementSource::LegacyManagedConfigTomlFromMdm;
-    let requirement = McpServerRequirement::Command(McpServerCommandMatcher {
-        executable: "company-cli".to_string(),
-        args: vec![
-            McpServerValueMatcher::Exact {
-                value: "mcp".to_string(),
-            },
-            McpServerValueMatcher::Exact {
-                value: "proxy".to_string(),
-            },
-            McpServerValueMatcher::Exact {
-                value: "--server".to_string(),
-            },
-            McpServerValueMatcher::Regex {
-                expression:
-                    r"^https://[A-Za-z0-9-]+\.mcp\.internal\.example\.com(?::443)?(?:/.*)?$"
-                        .to_string(),
-            },
-        ],
-    });
-    let requirements = Sourced::new(
-        BTreeMap::from([
-            ("internal_mcp_proxy".to_string(), requirement.clone()),
-            ("wrong-order".to_string(), requirement.clone()),
-            ("trailing-arg".to_string(), requirement.clone()),
-            ("wrong-host".to_string(), requirement),
-        ]),
-        source.clone(),
-    );
-
-    filter_mcp_servers_by_requirements(&mut servers, Some(&requirements));
-
-    let reason = Some(McpServerDisabledReason::Requirements { source });
-    assert_eq!(
-        servers
-            .iter()
-            .map(|(name, server)| (
-                name.clone(),
-                (server.enabled, server.disabled_reason.clone())
-            ))
-            .collect::<HashMap<String, (bool, Option<McpServerDisabledReason>)>>(),
-        HashMap::from([
-            ("internal_mcp_proxy".to_string(), (true, None)),
-            ("unlisted".to_string(), (false, reason.clone())),
-            ("wrong-order".to_string(), (false, reason.clone())),
-            ("trailing-arg".to_string(), (false, reason.clone())),
-            ("wrong-host".to_string(), (false, reason)),
-        ])
-    );
-}
-
-#[test]
-fn filter_mcp_servers_by_allowlist_blocks_all_when_empty() {
-    let mut servers = HashMap::from([
-        ("server-a".to_string(), stdio_mcp("cmd-a")),
-        ("server-b".to_string(), http_mcp("https://example.com/b")),
-    ]);
-
-    servers.get_mut("server-b").expect("server-b").enabled = false;
-    let source = RequirementSource::LegacyManagedConfigTomlFromMdm;
-    let requirements = Sourced::new(BTreeMap::new(), source.clone());
-    filter_mcp_servers_by_requirements(&mut servers, Some(&requirements));
-    filter_mcp_servers_by_requirements(&mut servers, Some(&requirements));
-
-    let reason = Some(McpServerDisabledReason::Requirements { source });
-    assert_eq!(
-        servers
-            .iter()
-            .map(|(name, server)| (
-                name.clone(),
-                (server.enabled, server.disabled_reason.clone())
-            ))
-            .collect::<HashMap<String, (bool, Option<McpServerDisabledReason>)>>(),
-        HashMap::from([
-            ("server-a".to_string(), (false, reason)),
-            (
-                "server-b".to_string(),
-                (
-                    false,
-                    Some(McpServerDisabledReason::ExplicitAndRequirements {
-                        source: requirements.source.clone(),
-                    })
-                ),
-            ),
-        ])
-    );
-}
-
-#[test]
-fn filter_plugin_mcp_servers_without_allowlists_does_not_filter_any_plugin() {
-    let original_servers = HashMap::from([
-        ("server-a".to_string(), stdio_mcp("cmd-a")),
-        ("server-b".to_string(), http_mcp("https://example.com/b")),
-    ]);
-    let requirements = Sourced::new(
-        BTreeMap::from([(
-            "sites@openai-bundled".to_string(),
-            codex_config::PluginRequirementsToml { mcp_servers: None },
-        )]),
-        RequirementSource::LegacyManagedConfigTomlFromMdm,
-    );
-
-    for plugin_name in ["sites@openai-bundled", "sample@test"] {
-        let mut servers = original_servers.clone();
-        filter_plugin_mcp_servers_by_requirements(plugin_name, &mut servers, Some(&requirements));
-
-        assert_eq!(servers, original_servers);
-    }
-}
-
-#[test]
-fn filter_plugin_mcp_servers_by_empty_allowlist_blocks_all() {
-    let mut servers = HashMap::from([
-        ("server-a".to_string(), stdio_mcp("cmd-a")),
-        ("server-b".to_string(), http_mcp("https://example.com/b")),
-    ]);
-    let source = RequirementSource::LegacyManagedConfigTomlFromMdm;
-    let requirements = Sourced::new(
-        BTreeMap::from([(
-            "sample@test".to_string(),
-            codex_config::PluginRequirementsToml {
-                mcp_servers: Some(BTreeMap::new()),
-            },
-        )]),
-        source.clone(),
-    );
-
-    filter_plugin_mcp_servers_by_requirements("sample@test", &mut servers, Some(&requirements));
-
-    let reason = Some(McpServerDisabledReason::Requirements { source });
-    assert_eq!(
-        servers
-            .iter()
-            .map(|(name, server)| (
-                name.clone(),
-                (server.enabled, server.disabled_reason.clone())
-            ))
-            .collect::<HashMap<String, (bool, Option<McpServerDisabledReason>)>>(),
-        HashMap::from([
-            ("server-a".to_string(), (false, reason.clone())),
-            ("server-b".to_string(), (false, reason)),
-        ])
-    );
-}
-
-#[test]
-fn filter_plugin_mcp_servers_by_allowlist_enforces_plugin_and_identity_rules() {
-    const MATCHED_SERVER: &str = "matched-should-allow";
-    const MISMATCHED_SERVER: &str = "mismatched-should-disable";
-    const UNLISTED_SERVER: &str = "unlisted-should-disable";
-    const GOOD_CMD: &str = "good-cmd";
-
-    let mut servers = HashMap::from([
-        (MATCHED_SERVER.to_string(), stdio_mcp(GOOD_CMD)),
-        (MISMATCHED_SERVER.to_string(), stdio_mcp("bad-cmd")),
-        (
-            UNLISTED_SERVER.to_string(),
-            http_mcp("https://example.com/mcp"),
-        ),
-    ]);
-    let source = RequirementSource::LegacyManagedConfigTomlFromMdm;
-    let requirements = Sourced::new(
-        BTreeMap::from([(
-            "sample@test".to_string(),
-            codex_config::PluginRequirementsToml {
-                mcp_servers: Some(BTreeMap::from([
-                    (
-                        MATCHED_SERVER.to_string(),
-                        McpServerRequirement::Identity {
-                            identity: McpServerIdentity::Command {
-                                command: GOOD_CMD.to_string(),
-                            },
-                        },
-                    ),
-                    (
-                        MISMATCHED_SERVER.to_string(),
-                        McpServerRequirement::Identity {
-                            identity: McpServerIdentity::Command {
-                                command: GOOD_CMD.to_string(),
-                            },
-                        },
-                    ),
-                ])),
-            },
-        )]),
-        source.clone(),
-    );
-
-    filter_plugin_mcp_servers_by_requirements("sample@test", &mut servers, Some(&requirements));
-
-    let reason = Some(McpServerDisabledReason::Requirements { source });
-    assert_eq!(
-        servers
-            .iter()
-            .map(|(name, server)| (
-                name.clone(),
-                (server.enabled, server.disabled_reason.clone())
-            ))
-            .collect::<HashMap<String, (bool, Option<McpServerDisabledReason>)>>(),
-        HashMap::from([
-            (MATCHED_SERVER.to_string(), (true, None)),
-            (MISMATCHED_SERVER.to_string(), (false, reason.clone())),
-            (UNLISTED_SERVER.to_string(), (false, reason)),
-        ])
-    );
-}
-
-#[test]
-fn filter_plugin_mcp_servers_by_allowlist_blocks_unlisted_plugin() {
-    let mut servers = HashMap::from([("server-a".to_string(), stdio_mcp("cmd-a"))]);
-    let source = RequirementSource::LegacyManagedConfigTomlFromMdm;
-    let requirements = Sourced::new(
-        BTreeMap::from([(
-            "other@test".to_string(),
-            codex_config::PluginRequirementsToml {
-                mcp_servers: Some(BTreeMap::from([(
-                    "server-a".to_string(),
-                    McpServerRequirement::Identity {
-                        identity: McpServerIdentity::Command {
-                            command: "cmd-a".to_string(),
-                        },
-                    },
-                )])),
-            },
-        )]),
-        source.clone(),
-    );
-
-    filter_plugin_mcp_servers_by_requirements("sample@test", &mut servers, Some(&requirements));
-
-    assert_eq!(
-        servers
-            .iter()
-            .map(|(name, server)| (
-                name.clone(),
-                (server.enabled, server.disabled_reason.clone())
-            ))
-            .collect::<HashMap<String, (bool, Option<McpServerDisabledReason>)>>(),
-        HashMap::from([(
-            "server-a".to_string(),
-            (
-                false,
-                Some(McpServerDisabledReason::Requirements { source })
-            )
-        )])
-    );
-}
-
-#[test]
-fn filter_plugin_mcp_servers_by_matchers_enforces_name_and_invocation() {
-    const MATCHED_SERVER: &str = "matched";
-    const MISMATCHED_SERVER: &str = "mismatched";
-    const UNLISTED_SERVER: &str = "unlisted";
-
-    let mut servers = HashMap::from([
-        (
-            MATCHED_SERVER.to_string(),
-            stdio_mcp_with_args("company-cli", &["approved"]),
-        ),
-        (
-            MISMATCHED_SERVER.to_string(),
-            stdio_mcp_with_args("company-cli", &["rejected"]),
-        ),
-        (
-            UNLISTED_SERVER.to_string(),
-            stdio_mcp_with_args("company-cli", &["approved"]),
-        ),
-    ]);
-    let source = RequirementSource::LegacyManagedConfigTomlFromMdm;
-    let requirement = McpServerRequirement::Command(McpServerCommandMatcher {
-        executable: "company-cli".to_string(),
-        args: vec![McpServerValueMatcher::Exact {
-            value: "approved".to_string(),
-        }],
-    });
-    let requirements = Sourced::new(
-        BTreeMap::from([(
-            "sample@test".to_string(),
-            codex_config::PluginRequirementsToml {
-                mcp_servers: Some(BTreeMap::from([
-                    (MATCHED_SERVER.to_string(), requirement.clone()),
-                    (MISMATCHED_SERVER.to_string(), requirement),
-                ])),
-            },
-        )]),
-        source.clone(),
-    );
-
-    filter_plugin_mcp_servers_by_requirements("sample@test", &mut servers, Some(&requirements));
-
-    let reason = Some(McpServerDisabledReason::Requirements { source });
-    assert_eq!(
-        servers
-            .iter()
-            .map(|(name, server)| (
-                name.clone(),
-                (server.enabled, server.disabled_reason.clone())
-            ))
-            .collect::<HashMap<String, (bool, Option<McpServerDisabledReason>)>>(),
-        HashMap::from([
-            (MATCHED_SERVER.to_string(), (true, None)),
-            (MISMATCHED_SERVER.to_string(), (false, reason.clone())),
-            (UNLISTED_SERVER.to_string(), (false, reason)),
-        ])
-    );
-}
-
-#[tokio::test]
-async fn rebuild_with_session_layers_refreshes_requirements() -> std::io::Result<()> {
-    let service_config = codex_config::ConfigServer {
-        base_url: "https://policy.example/settings".into(),
-        oauth: None,
-    };
-    let codex_home = TempDir::new()?;
-    let user_file = AbsolutePathBuf::resolve_path_against_base(CONFIG_TOML_FILE, codex_home.path());
-    let project_dot_codex =
-        AbsolutePathBuf::resolve_path_against_base("project/.codex", codex_home.path());
-    let mcp_requirements = BTreeMap::from([
-        (
-            "session_overrides_user".to_string(),
-            McpServerRequirement::Identity {
-                identity: McpServerIdentity::Command {
-                    command: "session-command".to_string(),
-                },
-            },
-        ),
-        (
-            "managed_overrides_session".to_string(),
-            McpServerRequirement::Identity {
-                identity: McpServerIdentity::Command {
-                    command: "managed-command".to_string(),
-                },
-            },
-        ),
-        (
-            "fresh_global".to_string(),
-            McpServerRequirement::Identity {
-                identity: McpServerIdentity::Command {
-                    command: "fresh-global-command".to_string(),
-                },
-            },
-        ),
-        (
-            "fresh_project".to_string(),
-            McpServerRequirement::Identity {
-                identity: McpServerIdentity::Command {
-                    command: "fresh-project-command".to_string(),
-                },
-            },
-        ),
-    ]);
-    let requirements_toml = codex_config::ConfigRequirementsToml {
-        config_server: Some(service_config.clone()),
-        mcp_servers: Some(mcp_requirements.clone()),
-        ..Default::default()
-    };
-    let requirements = codex_config::ConfigRequirements {
-        mcp_servers: Some(Sourced::new(mcp_requirements, RequirementSource::Unknown)),
-        ..Default::default()
-    };
-    let refreshed_layer_stack = ConfigLayerStack::new(
-        vec![
-            ConfigLayerEntry::new(
-                ConfigLayerSource::User {
-                    file: user_file.clone(),
-                    profile: None,
-                },
-                toml::toml! {
-                    [mcp_servers.session_overrides_user]
-                    command = "new-user-command"
-                    [mcp_servers.managed_overrides_session]
-                    command = "new-user-command"
-                    [mcp_servers.fresh_global]
-                    command = "fresh-global-command"
-                }
-                .into(),
-            ),
-            ConfigLayerEntry::new(
-                ConfigLayerSource::Project {
-                    dot_codex_folder: project_dot_codex.clone(),
-                },
-                toml::toml! {
-                    [mcp_servers.fresh_project]
-                    command = "fresh-project-command"
-                }
-                .into(),
-            ),
-            ConfigLayerEntry::new(
-                ConfigLayerSource::LegacyManagedConfigTomlFromMdm,
-                toml::toml! {
-                    [mcp_servers.managed_overrides_session]
-                    command = "managed-command"
-                }
-                .into(),
-            ),
-        ],
-        requirements,
-        requirements_toml,
-    )
-    .map_err(std::io::Error::other)?
-    .with_applied_config_server(Some(service_config));
-    let thread_layer_stack = ConfigLayerStack::new(
-        vec![
-            ConfigLayerEntry::new(
-                ConfigLayerSource::User {
-                    file: user_file.clone(),
-                    profile: None,
-                },
-                toml::toml! {
-                    [mcp_servers.session_overrides_user]
-                    command = "old-user-command"
-                    [mcp_servers.managed_overrides_session]
-                    command = "old-user-command"
-                    [mcp_servers.fresh_global]
-                    command = "old-global-command"
-                }
-                .into(),
-            ),
-            ConfigLayerEntry::new(
-                ConfigLayerSource::Project {
-                    dot_codex_folder: project_dot_codex,
-                },
-                toml::toml! {
-                    [mcp_servers.fresh_project]
-                    command = "old-project-command"
-                }
-                .into(),
-            ),
-            ConfigLayerEntry::new(
-                ConfigLayerSource::SessionFlags,
-                toml::toml! {
-                    [mcp_servers.session_overrides_user]
-                    command = "session-command"
-                    [mcp_servers.managed_overrides_session]
-                    command = "session-command"
-                    [mcp_servers.blocked_session]
-                    command = "blocked-session-command"
-                }
-                .into(),
-            ),
-            ConfigLayerEntry::new(
-                ConfigLayerSource::LegacyManagedConfigTomlFromMdm,
-                toml::toml! {
-                    [mcp_servers.managed_overrides_session]
-                    command = "old-managed-command"
-                }
-                .into(),
-            ),
-        ],
-        Default::default(),
-        Default::default(),
-    )
-    .map_err(std::io::Error::other)?;
-    let thread_toml = thread_layer_stack
-        .effective_config()
-        .try_into()
-        .map_err(|err| std::io::Error::new(std::io::ErrorKind::InvalidData, err))?;
-    let thread_config = Config::load_config_with_layer_stack(
-        LOCAL_FS.as_ref(),
-        thread_toml,
-        ConfigOverrides {
-            cwd: Some(codex_home.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-        thread_layer_stack,
-    )
-    .await?;
-    let config = Config::rebuild_with_session_layers(
-        &thread_config.config_layer_stack,
-        thread_config.cwd.to_path_buf(),
-        &refreshed_layer_stack,
-        codex_home.abs(),
-    )
-    .await?;
-    assert_eq!(
-        config.config_layer_stack.applied_config_server(),
-        refreshed_layer_stack.applied_config_server()
-    );
-
-    // User-only refreshes keep this policy; managed refreshes must supply it.
-    let mut missing_policy = config.clone();
-    missing_policy.config_layer_stack = missing_policy
-        .config_layer_stack
-        .with_applied_config_server(/*service_config*/ None);
-    assert!(
-        config
-            .resolve_runtime_refresh(&missing_policy, RuntimeConfigRefresh::User)
-            .is_ok()
-    );
-    assert!(
-        config
-            .resolve_runtime_refresh(&missing_policy, RuntimeConfigRefresh::Mcp)
-            .is_err()
-    );
-
-    assert_eq!(
-        config.mcp_servers.get(),
-        &HashMap::from([
-            (
-                "session_overrides_user".to_string(),
-                stdio_mcp("session-command"),
-            ),
-            (
-                "managed_overrides_session".to_string(),
-                stdio_mcp("managed-command"),
-            ),
-            (
-                "fresh_global".to_string(),
-                stdio_mcp("fresh-global-command"),
-            ),
-            (
-                "fresh_project".to_string(),
-                stdio_mcp("fresh-project-command"),
-            ),
-            (
-                "blocked_session".to_string(),
-                McpServerConfig {
-                    enabled: false,
-                    disabled_reason: Some(McpServerDisabledReason::Requirements {
-                        source: RequirementSource::Unknown,
-                    }),
-                    ..stdio_mcp("blocked-session-command")
-                },
-            ),
-        ])
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn rebuild_with_session_layers_refreshes_plugin_derived_mcp_config() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-    let plugin_root = codex_home
-        .path()
-        .join("plugins/cache")
-        .join("test/sample/local");
-    std::fs::create_dir_all(plugin_root.join(".codex-plugin"))?;
-    std::fs::write(
-        plugin_root.join(".codex-plugin/plugin.json"),
-        r#"{"name":"sample"}"#,
-    )?;
-    std::fs::write(
-        plugin_root.join(".mcp.json"),
-        r#"{
-  "mcpServers": {
-    "sample": {
-      "type": "http",
-      "url": "https://sample.example/mcp"
-    }
-  }
-}"#,
-    )?;
-
-    let user_file = AbsolutePathBuf::resolve_path_against_base(CONFIG_TOML_FILE, codex_home.path());
-    let refreshed_layer_stack = ConfigLayerStack::new(
-        vec![ConfigLayerEntry::new(
-            ConfigLayerSource::User {
-                file: user_file.clone(),
-                profile: None,
-            },
-            toml::toml! {
-                [features]
-                plugins = true
-
-                [plugins."sample@test"]
-                enabled = true
-            }
-            .into(),
-        )],
-        Default::default(),
-        Default::default(),
-    )?;
-    let thread_layer_stack = ConfigLayerStack::new(
-        vec![ConfigLayerEntry::new(
-            ConfigLayerSource::User {
-                file: user_file,
-                profile: None,
-            },
-            toml::toml! {
-                [features]
-                plugins = false
-
-                [plugins."sample@test"]
-                enabled = true
-            }
-            .into(),
-        )],
-        Default::default(),
-        Default::default(),
-    )?;
-    let thread_config = Config::load_config_with_layer_stack(
-        LOCAL_FS.as_ref(),
-        thread_layer_stack.effective_config().try_into()?,
-        ConfigOverrides {
-            cwd: Some(codex_home.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-        thread_layer_stack,
-    )
-    .await?;
-    let config = Config::rebuild_with_session_layers(
-        &thread_config.config_layer_stack,
-        thread_config.cwd.to_path_buf(),
-        &refreshed_layer_stack,
-        codex_home.abs(),
-    )
-    .await?;
-    let plugins_manager =
-        plugins_manager_for_config(&config, auth_manager_from_optional_auth(/*auth*/ None));
-    let mcp_config = config.to_mcp_config(&plugins_manager).await;
-    let configured_servers = mcp_config.mcp_server_catalog.configured_servers();
-
-    assert_eq!(
-        configured_servers.get("sample"),
-        Some(&http_mcp("https://sample.example/mcp"))
-    );
-    assert_eq!(
-        mcp_config
-            .mcp_server_catalog
-            .plugin_attributions_by_server(),
-        HashMap::from([(
-            codex_mcp::McpServerKey::in_environment(
-                codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID,
-                "sample",
-            ),
-            McpPluginAttribution::new("sample@test".to_string(), "sample".to_string())
-                .with_host_root(PathUri::from_host_native_path(&plugin_root)?),
-        )])
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn mcp_launch_cwds_follow_the_runtime_feature() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-    let plugin_root = codex_home.path().join("plugins/cache/test/sample/local");
-    std::fs::create_dir_all(plugin_root.join(".codex-plugin"))?;
-    std::fs::write(
-        plugin_root.join(".codex-plugin/plugin.json"),
-        r#"{"name":"sample"}"#,
-    )?;
-    std::fs::write(
-        plugin_root.join(".mcp.json"),
-        r#"{"mcpServers":{"sample":{"command":"sample","enabled":false},"other":{"command":"other"}}}"#,
-    )?;
-    let user_config = toml::toml! {
-        [features]
-        plugins = true
-        mcp_connection_sharing = true
-
-        [plugins."sample@test"]
-        enabled = true
-
-        [mcp_servers.node_repl]
-        command = "test-repl"
-
-        [mcp_servers.artifact_session]
-        command = "test-repl"
-
-        [mcp_servers.other_repl]
-        command = "custom-repl"
-    };
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        toml::to_string(&user_config)?,
-    )?;
-
-    let mut config = ConfigBuilder::default()
-        .codex_home(codex_home.path().to_path_buf())
-        .build()
-        .await?;
-    config.mcp_launch_cwds = Arc::new(McpLaunchCwds {
-        plugins: HashMap::from([(
-            "sample@test".to_string(),
-            HashMap::from([("sample".to_string(), config.codex_home.clone())]),
-        )]),
-        configured: ["node_repl", "artifact_session", "other_repl"]
-            .into_iter()
-            .map(|name| {
-                (
-                    name.to_string(),
-                    ("test-repl".to_string(), config.codex_home.clone()),
-                )
-            })
-            .collect(),
-    });
-    let plugins_manager =
-        plugins_manager_for_config(&config, auth_manager_from_optional_auth(/*auth*/ None));
-    assert!(config.features.enabled(Feature::McpSharedReplCwd));
-    for enabled in [true, false, true] {
-        let mut incoming = config.clone();
-        incoming
-            .features
-            .set_enabled(Feature::McpSharedReplCwd, enabled)?;
-        config = config.resolve_runtime_refresh(&incoming, RuntimeConfigRefresh::User)?;
-        let mcp_config = config.to_mcp_config(&plugins_manager).await;
-        let configured_servers = mcp_config.mcp_server_catalog.configured_servers();
-        for (name, command) in [
-            ("sample", "sample"),
-            ("node_repl", "test-repl"),
-            ("artifact_session", "test-repl"),
-        ] {
-            let mut expected = stdio_mcp(command);
-            expected.enabled = name != "sample";
-            let McpServerTransportConfig::Stdio { cwd, .. } = &mut expected.transport else {
-                unreachable!();
-            };
-            *cwd = enabled.then(|| LegacyAppPathString::from_abs_path(&config.codex_home));
-            assert_eq!(configured_servers[name], expected);
-        }
-        assert_eq!(configured_servers["other"], stdio_mcp("other"));
-        assert_eq!(configured_servers["other_repl"], stdio_mcp("custom-repl"));
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn to_mcp_config_omits_plugin_id_when_user_server_shadows_plugin_mcp() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-    let plugin_root = codex_home
-        .path()
-        .join("plugins/cache")
-        .join("test/sample/local");
-    std::fs::create_dir_all(plugin_root.join(".codex-plugin"))?;
-    std::fs::write(
-        plugin_root.join(".codex-plugin/plugin.json"),
-        r#"{"name":"sample"}"#,
-    )?;
-    std::fs::write(
-        plugin_root.join(".mcp.json"),
-        r#"{
-  "mcpServers": {
-    "sample": {
-      "type": "http",
-      "url": "https://plugin.example/mcp"
-    }
-  }
-}"#,
-    )?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"
-[features]
-plugins = true
-
-[mcp_servers.sample]
-url = "https://user.example/mcp"
-
-[plugins."sample@test"]
-enabled = true
-"#,
-    )?;
-
-    let config = ConfigBuilder::default()
-        .codex_home(codex_home.path().to_path_buf())
-        .build()
-        .await?;
-    let plugins_manager =
-        plugins_manager_for_config(&config, auth_manager_from_optional_auth(/*auth*/ None));
-    let mcp_config = config.to_mcp_config(&plugins_manager).await;
-    let configured_servers = mcp_config.mcp_server_catalog.configured_servers();
-
-    assert_eq!(
-        configured_servers.get("sample"),
-        Some(&http_mcp("https://user.example/mcp"))
-    );
-    assert!(
-        mcp_config
-            .mcp_server_catalog
-            .plugin_attributions_by_server()
-            .is_empty()
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn selected_plugin_wins_after_discovered_plugin_requirements() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-    let plugin_root = codex_home
-        .path()
-        .join("plugins/cache")
-        .join("test/sample/local");
-    std::fs::create_dir_all(plugin_root.join(".codex-plugin"))?;
-    std::fs::write(
-        plugin_root.join(".codex-plugin/plugin.json"),
-        r#"{"name":"sample"}"#,
-    )?;
-    std::fs::write(
-        plugin_root.join(".mcp.json"),
-        r#"{
-  "mcpServers": {
-    "sample": {
-      "type": "http",
-      "url": "https://sample.example/mcp"
-    },
-    "unlisted": {
-      "type": "http",
-      "url": "https://unlisted.example/mcp"
-    }
-  }
-}"#,
-    )?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"
-[features]
-plugins = true
-
-[plugins."sample@test"]
-enabled = true
-"#,
-    )?;
-
-    let config = ConfigBuilder::default()
-        .codex_home(codex_home.path().to_path_buf())
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"
-[plugins."sample@test".mcp_servers.sample.identity]
-url = "https://sample.example/mcp"
-"#,
-            ),
-        )
-        .build()
-        .await?;
-    let plugins_manager =
-        plugins_manager_for_config(&config, auth_manager_from_optional_auth(/*auth*/ None));
-    let mcp_config = config.to_mcp_config(&plugins_manager).await;
-    let configured_servers = mcp_config.mcp_server_catalog.configured_servers();
-
-    assert_eq!(
-        configured_servers
-            .get("sample")
-            .map(|server| (server.enabled, server.disabled_reason.clone())),
-        Some((true, None))
-    );
-    assert_eq!(
-        configured_servers
-            .get("unlisted")
-            .map(|server| (server.enabled, server.disabled_reason.clone())),
-        Some((
-            false,
-            Some(McpServerDisabledReason::Requirements {
-                source: RequirementSource::EnterpriseManaged {
-                    id: "req_1".to_string(),
-                    name: "Base requirements".to_string(),
-                },
-            })
-        ))
-    );
-
-    let selected = http_mcp("https://selected.example/mcp");
-    let mcp_config = config
-        .to_mcp_config_with_plugin_registrations(
-            &plugins_manager,
-            [McpServerRegistration::from_selected_plugin(
-                "unlisted".to_string(),
-                McpPluginAttribution::new(
-                    "selected-root".to_string(),
-                    "Selected Plugin".to_string(),
-                ),
-                /*selection_order*/ 0,
-                codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID,
-                selected.clone(),
-            )],
-        )
-        .await;
-
-    assert_eq!(
-        mcp_config
-            .mcp_server_catalog
-            .server(&codex_mcp::McpServerKey::in_environment(
-                codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID,
-                "unlisted",
-            ))
-            .map(|server| (server.source().clone(), server.config().clone())),
-        Some((
-            codex_mcp::McpServerSource::SelectedPlugin(McpPluginAttribution::new(
-                "selected-root".to_string(),
-                "Selected Plugin".to_string(),
-            )),
-            selected,
-        ))
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn to_mcp_config_empty_mcp_requirements_disable_plugin_mcps() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-    let plugin_root = codex_home
-        .path()
-        .join("plugins/cache")
-        .join("test/sample/local");
-    std::fs::create_dir_all(plugin_root.join(".codex-plugin"))?;
-    std::fs::write(
-        plugin_root.join(".codex-plugin/plugin.json"),
-        r#"{"name":"sample"}"#,
-    )?;
-    std::fs::write(
-        plugin_root.join(".mcp.json"),
-        r#"{
-  "mcpServers": {
-    "sample": {
-      "type": "http",
-      "url": "https://sample.example/mcp"
-    }
-  }
-}"#,
-    )?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"
-[features]
-plugins = true
-
-[plugins."sample@test"]
-enabled = true
-"#,
-    )?;
-
-    let config = ConfigBuilder::default()
-        .codex_home(codex_home.path().to_path_buf())
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"
-[mcp_servers]
-"#,
-            ),
-        )
-        .build()
-        .await?;
-    let plugins_manager =
-        plugins_manager_for_config(&config, auth_manager_from_optional_auth(/*auth*/ None));
-    let mcp_config = config.to_mcp_config(&plugins_manager).await;
-    let configured_servers = mcp_config.mcp_server_catalog.configured_servers();
-
-    assert_eq!(
-        configured_servers
-            .get("sample")
-            .map(|server| (server.enabled, server.disabled_reason.clone())),
-        Some((
-            false,
-            Some(McpServerDisabledReason::Requirements {
-                source: RequirementSource::EnterpriseManaged {
-                    id: "req_1".to_string(),
-                    name: "Base requirements".to_string(),
-                },
-            })
-        ))
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn add_dir_override_extends_workspace_writable_roots() -> std::io::Result<()> {
-    let temp_dir = TempDir::new()?;
-    let frontend = temp_dir.path().join("frontend");
-    let backend = temp_dir.path().join("backend");
-    std::fs::create_dir_all(&frontend)?;
-    std::fs::create_dir_all(&backend)?;
-
-    let overrides = ConfigOverrides {
-        cwd: Some(frontend),
-        // Preserve Windows coverage of the default read-only fallback.
-        sandbox_mode: cfg!(target_os = "windows").then_some(SandboxMode::WorkspaceWrite),
-        permission_profile: (!cfg!(target_os = "windows")).then_some(
-            PermissionProfile::workspace_write_with(
-                &[],
-                NetworkSandboxPolicy::Restricted,
-                /*exclude_tmpdir_env_var*/ true,
-                /*exclude_slash_tmp*/ true,
-            ),
-        ),
-        additional_writable_roots: vec![PathBuf::from("../backend"), backend.clone()],
-        ..Default::default()
-    };
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        overrides,
-        temp_dir.path().abs(),
-    )
-    .await?;
-
-    let expected_backend = backend.abs();
-    if cfg!(target_os = "windows") {
-        assert_eq!(
-            config.permissions.permission_profile(),
-            &PermissionProfile::read_only()
-        );
-    } else {
-        assert!(
-            config
-                .permissions
-                .file_system_sandbox_policy()
-                .can_write_local_path_with_cwd(expected_backend.as_path(), config.cwd.as_path())
-        );
-        let writable_roots = config.permissions.user_visible_workspace_roots();
-        assert_eq!(
-            writable_roots
-                .iter()
-                .filter(|root| **root == expected_backend)
-                .count(),
-            1,
-            "expected single writable root entry for {}",
-            expected_backend.display()
-        );
-    }
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn sqlite_home_defaults_to_codex_home_for_workspace_write() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        ConfigOverrides {
-            sandbox_mode: Some(SandboxMode::WorkspaceWrite),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        (
-            config.sqlite.home(),
-            config.sqlite.logs_db_path(),
-            &config.log_dir
-        ),
-        (
-            codex_home.path(),
-            codex_home.path().join("logs_2.sqlite"),
-            &codex_home.path().join("log"),
-        ),
-    );
-    assert_eq!(config.configured_log_dir(), None);
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn log_dir_routes_logs_without_moving_state() -> std::io::Result<()> {
-    let home = TempDir::new()?;
-    let diagnostics = home.path().join("diagnostics").abs();
-    std::fs::write(
-        home.path().join(CONFIG_TOML_FILE),
-        format!("log_dir = {:?}\n", diagnostics.as_path()),
-    )?;
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(home.path().to_path_buf())
-        .fallback_cwd(Some(home.path().to_path_buf()))
-        .build()
-        .await?;
-    assert_eq!(
-        (
-            config.sqlite.home(),
-            config.sqlite.logs_db_path().parent(),
-            config.log_dir.as_path(),
-            config.configured_log_dir()
-        ),
-        (
-            home.path(),
-            Some(diagnostics.as_path()),
-            diagnostics.as_path(),
-            Some(diagnostics.as_path())
-        ),
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn managed_sqlite_home_preserves_configured_log_dir() -> std::io::Result<()> {
-    let home = TempDir::new()?;
-    let diagnostics = home.path().join("diagnostics");
-    let state = home.path().join("managed-state");
-    for (user_config, requirements) in [
-        (
-            format!("log_dir = {diagnostics:?}\n"),
-            format!("sqlite_home = {state:?}"),
-        ),
-        (
-            String::new(),
-            format!("sqlite_home = {state:?}\nlog_dir = {diagnostics:?}"),
-        ),
-    ] {
-        std::fs::write(home.path().join(CONFIG_TOML_FILE), user_config)?;
-        let config = load_with_enterprise_requirement(&home, requirements).await?;
-        assert_eq!(
-            (
-                config.sqlite.logs_db_path().parent(),
-                config.log_dir.as_path(),
-                config.configured_log_dir(),
-            ),
-            (
-                Some(state.as_path()),
-                diagnostics.as_path(),
-                Some(diagnostics.as_path()),
-            ),
-        );
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn workspace_write_includes_configured_writable_root_once_without_memories_root()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let memories_root = codex_home.path().join("memories");
-    let writable_root = codex_home.path().join("writable").abs();
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            sandbox_workspace_write: Some(SandboxWorkspaceWrite {
-                writable_roots: vec![writable_root.clone(), writable_root.clone()],
-                ..Default::default()
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            sandbox_mode: Some(SandboxMode::WorkspaceWrite),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    if cfg!(target_os = "windows") {
-        assert_eq!(
-            config.permissions.permission_profile(),
-            &PermissionProfile::read_only()
-        );
-    } else {
-        assert!(
-            !memories_root.exists(),
-            "expected config load not to create memories root at {}",
-            memories_root.display()
-        );
-        let expected_memories_root = memories_root.abs();
-        assert!(
-            config
-                .permissions
-                .file_system_sandbox_policy()
-                .can_write_local_path_with_cwd(writable_root.as_path(), config.cwd.as_path())
-        );
-        let writable_roots = config.permissions.user_visible_workspace_roots();
-        assert!(!writable_roots.contains(&expected_memories_root));
-        assert_eq!(
-            writable_roots
-                .iter()
-                .filter(|root| **root == writable_root)
-                .count(),
-            1,
-            "expected single writable root entry for {}",
-            writable_root.display()
-        );
-    }
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn memory_tool_makes_memories_root_readable_without_creating_or_widening_writes()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = TempDir::new()?;
-    let memories_root = codex_home.path().join("memories_v2");
-    let memories_root_abs = memories_root.abs();
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            features: Some(FeaturesToml::from(BTreeMap::from([(
-                "memories".to_string(),
-                true,
-            )]))),
-            sandbox_workspace_write: Some(SandboxWorkspaceWrite {
-                exclude_tmpdir_env_var: true,
-                exclude_slash_tmp: true,
-                ..Default::default()
-            }),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd.path().to_path_buf()),
-            sandbox_mode: Some(SandboxMode::WorkspaceWrite),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert!(
-        !memories_root.exists(),
-        "expected config load not to create memories root at {}",
-        memories_root.display()
-    );
-    let file_system_policy = config.permissions.file_system_sandbox_policy();
-    assert!(
-        file_system_policy.can_read_local_path_with_cwd(memories_root_abs.as_path(), cwd.path())
-    );
-    assert!(
-        !file_system_policy.can_write_local_path_with_cwd(memories_root_abs.as_path(), cwd.path())
-    );
-
-    if cfg!(target_os = "windows") {
-        assert_eq!(
-            config.permissions.permission_profile(),
-            &PermissionProfile::read_only()
-        );
-    } else {
-        assert!(file_system_policy.can_write_local_path_with_cwd(cwd.path(), cwd.path()));
-        let writable_roots = config.permissions.user_visible_workspace_roots();
-        assert!(!writable_roots.contains(&memories_root_abs));
-    }
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn config_defaults_to_file_cli_auth_store_mode() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cfg = ConfigToml::default();
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.cli_auth_credentials_store_mode,
-        AuthCredentialsStoreMode::File,
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn config_resolves_explicit_keyring_auth_store_mode() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cfg = ConfigToml {
-        cli_auth_credentials_store: Some(AuthCredentialsStoreMode::Keyring),
-        ..Default::default()
-    };
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.cli_auth_credentials_store_mode,
-        resolve_cli_auth_credentials_store_mode(
-            AuthCredentialsStoreMode::Keyring,
-            env!("CARGO_PKG_VERSION"),
-        ),
-    );
-
-    Ok(())
-}
-
-#[test_case::test_case("https://managed.example/backend-api/"; "custom")]
-#[test_case::test_case(DEFAULT_CHATGPT_BASE_URL; "explicit_default")]
-#[tokio::test]
-async fn config_applies_managed_auth_store_and_chatgpt_base_url(
-    managed_url: &str,
-) -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let managed_store = AuthCredentialsStoreMode::Keyring;
-    let requirements = codex_config::ConfigRequirements {
-        cli_auth_credentials_store: Some(Sourced::new(managed_store, RequirementSource::Unknown)),
-        chatgpt_base_url: Some(Sourced::new(
-            managed_url.to_string(),
-            RequirementSource::Unknown,
-        )),
-        ..Default::default()
-    };
-    let config_layer_stack = ConfigLayerStack::new(
-        Vec::new(),
-        requirements,
-        codex_config::ConfigRequirementsToml::default(),
-    )?;
-
-    let config = Config::load_config_with_layer_stack(
-        LOCAL_FS.as_ref(),
-        ConfigToml {
-            cli_auth_credentials_store: Some(AuthCredentialsStoreMode::File),
-            chatgpt_base_url: Some("https://user.example/backend-api/".to_string()),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(codex_home.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-        config_layer_stack,
-    )
-    .await?;
-
-    assert_eq!(config.cli_auth_credentials_store_mode, managed_store);
-    assert_eq!(config.chatgpt_base_url, managed_url);
-    assert!(config.chatgpt_base_url_is_explicit);
-    assert_eq!(
-        config
-            .chatgpt_backend_url()
-            .resolve(&CodexAuth::from_api_key("sk-proj-fedramp-test-key")),
-        managed_url
-    );
-    assert!(config.startup_warnings.iter().any(|warning| {
-        warning.contains("Configured value for `cli_auth_credentials_store` is overridden")
-    }));
-    assert!(config.startup_warnings.iter().any(|warning| {
-        warning.contains("Configured value for `chatgpt_base_url` is overridden")
-    }));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn chatgpt_backend_url_defaults_follow_captured_auth() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let legacy = CodexAuth::from_api_key("legacy-key");
-    let marked = CodexAuth::from_api_key("sk-proj-fedramp-test-key");
-    let custom_url = "https://custom.example/backend-api/";
-    for configured_url in [None, Some(custom_url), Some(DEFAULT_CHATGPT_BASE_URL)] {
-        std::fs::write(
-            codex_home.path().join(CONFIG_TOML_FILE),
-            configured_url
-                .map(|url| format!("chatgpt_base_url = '{url}'\n"))
-                .unwrap_or_default(),
-        )?;
-        let mut config = ConfigBuilder::without_managed_config_for_tests()
-            .codex_home(codex_home.path().to_path_buf())
-            .fallback_cwd(Some(codex_home.path().to_path_buf()))
-            .build()
-            .await?;
-        let raw_url = configured_url.unwrap_or(DEFAULT_CHATGPT_BASE_URL);
-        let raw_auth_config = config.auth_config();
-        assert_eq!(
-            config.chatgpt_base_url_is_explicit,
-            configured_url.is_some()
-        );
-        for (auth, default_url) in [
-            (&legacy, DEFAULT_CHATGPT_BASE_URL),
-            (&marked, "https://gov.chatgpt.com/backend-api/"),
-            (&legacy, DEFAULT_CHATGPT_BASE_URL),
-        ] {
-            assert_eq!(
-                config.chatgpt_backend_url().resolve(auth),
-                configured_url.unwrap_or(default_url)
-            );
-            assert_eq!(config.chatgpt_base_url, raw_url);
-            assert_eq!(config.auth_config(), raw_auth_config);
-        }
-        if configured_url.is_none() {
-            config.chatgpt_base_url = custom_url.to_owned();
-            assert_eq!(config.chatgpt_backend_url().resolve(&marked), custom_url);
-        }
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn project_cannot_be_the_only_xaa_opt_in_source() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let config_layer_stack = ConfigLayerStack::new(
-        vec![ConfigLayerEntry::new(
-            ConfigLayerSource::Project {
-                dot_codex_folder: codex_home.path().join("project/.codex").abs(),
-            },
-            toml::toml! {
-                [features]
-                use_xaa = true
-            }
-            .into(),
-        )],
-        Default::default(),
-        Default::default(),
-    )?;
-    let cfg = config_layer_stack
-        .effective_config()
-        .try_into()
-        .map_err(|error| std::io::Error::new(std::io::ErrorKind::InvalidInput, error))?;
-
-    let error = Config::load_config_with_layer_stack(
-        LOCAL_FS.as_ref(),
-        cfg,
-        ConfigOverrides {
-            cwd: Some(codex_home.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-        config_layer_stack,
-    )
-    .await
-    .expect_err("project-only XAA opt-in must fail");
-
-    assert_eq!(error.kind(), std::io::ErrorKind::InvalidInput);
-    assert!(
-        error
-            .to_string()
-            .contains("must be selected in a non-project config layer")
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn config_resolves_default_oauth_store_mode() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cfg = ConfigToml::default();
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.mcp_oauth_credentials_store_mode,
-        resolve_mcp_oauth_credentials_store_mode(
-            OAuthCredentialsStoreMode::Auto,
-            env!("CARGO_PKG_VERSION"),
-        ),
-    );
-
-    Ok(())
-}
-
-#[test]
-fn local_dev_builds_force_file_cli_auth_store_modes() {
-    assert_eq!(
-        resolve_cli_auth_credentials_store_mode(
-            AuthCredentialsStoreMode::Keyring,
-            LOCAL_DEV_BUILD_VERSION,
-        ),
-        AuthCredentialsStoreMode::File,
-    );
-    assert_eq!(
-        resolve_cli_auth_credentials_store_mode(
-            AuthCredentialsStoreMode::Auto,
-            LOCAL_DEV_BUILD_VERSION,
-        ),
-        AuthCredentialsStoreMode::File,
-    );
-    assert_eq!(
-        resolve_cli_auth_credentials_store_mode(
-            AuthCredentialsStoreMode::Ephemeral,
-            LOCAL_DEV_BUILD_VERSION,
-        ),
-        AuthCredentialsStoreMode::Ephemeral,
-    );
-    assert_eq!(
-        resolve_cli_auth_credentials_store_mode(AuthCredentialsStoreMode::Keyring, "1.2.3"),
-        AuthCredentialsStoreMode::Keyring,
-    );
-}
-
-#[test]
-fn local_dev_builds_force_file_mcp_oauth_store_modes() {
-    assert_eq!(
-        resolve_mcp_oauth_credentials_store_mode(
-            OAuthCredentialsStoreMode::Keyring,
-            LOCAL_DEV_BUILD_VERSION,
-        ),
-        OAuthCredentialsStoreMode::File,
-    );
-    assert_eq!(
-        resolve_mcp_oauth_credentials_store_mode(
-            OAuthCredentialsStoreMode::Auto,
-            LOCAL_DEV_BUILD_VERSION,
-        ),
-        OAuthCredentialsStoreMode::File,
-    );
-    assert_eq!(
-        resolve_mcp_oauth_credentials_store_mode(OAuthCredentialsStoreMode::Keyring, "1.2.3"),
-        OAuthCredentialsStoreMode::Keyring,
-    );
-}
-
-#[tokio::test]
-async fn feedback_enabled_defaults_to_true() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cfg = ConfigToml {
-        feedback: Some(FeedbackConfigToml::default()),
-        ..Default::default()
-    };
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(config.feedback_enabled, true);
-
-    Ok(())
-}
-
-#[test]
-fn web_search_mode_defaults_to_cached_if_unset() {
-    let cfg = ConfigToml::default();
-    let features = Features::with_defaults();
-
-    assert_eq!(
-        resolve_web_search_mode(
-            &cfg,
-            &features,
-            &Constrained::allow_any(WebSearchMode::Cached),
-        ),
-        WebSearchMode::Cached,
-    );
-}
-
-#[test]
-fn web_search_mode_prefers_config_over_legacy_flags() {
-    let cfg = ConfigToml {
-        web_search: Some(WebSearchMode::Live),
-        ..Default::default()
-    };
-    let mut features = Features::with_defaults();
-    features.enable(Feature::WebSearchCached);
-
-    assert_eq!(
-        resolve_web_search_mode(
-            &cfg,
-            &features,
-            &Constrained::allow_any(WebSearchMode::Cached),
-        ),
-        WebSearchMode::Live
-    );
-}
-
-#[test]
-fn web_search_mode_disabled_overrides_legacy_request() {
-    let cfg = ConfigToml {
-        web_search: Some(WebSearchMode::Disabled),
-        ..Default::default()
-    };
-    let mut features = Features::with_defaults();
-    features.enable(Feature::WebSearchRequest);
-
-    assert_eq!(
-        resolve_web_search_mode(
-            &cfg,
-            &features,
-            &Constrained::allow_any(WebSearchMode::Cached),
-        ),
-        WebSearchMode::Disabled
-    );
-}
-
-#[test]
-fn web_search_mode_for_turn_preserves_indexed_for_disabled_permissions() {
-    let web_search_mode = Constrained::allow_any(WebSearchMode::Indexed);
-    let mode = resolve_web_search_mode_for_turn(
-        &web_search_mode,
-        /*web_search_mode_was_explicit*/ true,
-        &PermissionProfile::Disabled,
-        ProviderCapabilities::default(),
-    );
-
-    assert_eq!(mode, WebSearchMode::Indexed);
-}
-
-#[test]
-fn web_search_mode_for_turn_uses_preference_for_read_only() {
-    let web_search_mode = Constrained::allow_any(WebSearchMode::Cached);
-    let permission_profile = PermissionProfile::read_only();
-    let mode = resolve_web_search_mode_for_turn(
-        &web_search_mode,
-        /*web_search_mode_was_explicit*/ true,
-        &permission_profile,
-        ProviderCapabilities::default(),
-    );
-
-    assert_eq!(mode, WebSearchMode::Cached);
-}
-
-#[test]
-fn web_search_mode_for_turn_prefers_live_for_disabled_permissions() {
-    let web_search_mode = Constrained::allow_any(WebSearchMode::Cached);
-    let mode = resolve_web_search_mode_for_turn(
-        &web_search_mode,
-        /*web_search_mode_was_explicit*/ true,
-        &PermissionProfile::Disabled,
-        ProviderCapabilities::default(),
-    );
-
-    assert_eq!(mode, WebSearchMode::Live);
-}
-
-#[test]
-fn web_search_mode_for_turn_falls_back_when_provider_disallows_external_web_access() {
-    for preferred in [WebSearchMode::Live, WebSearchMode::Indexed] {
-        let web_search_mode = Constrained::allow_any(preferred);
-        let mode = resolve_web_search_mode_for_turn(
-            &web_search_mode,
-            /*web_search_mode_was_explicit*/ true,
-            &PermissionProfile::Disabled,
-            ProviderCapabilities {
-                external_web_access: false,
-                ..ProviderCapabilities::default()
-            },
-        );
-
-        assert_eq!(mode, WebSearchMode::Cached);
-    }
-}
-
-#[test]
-fn web_search_mode_for_turn_disables_when_external_access_and_cached_are_disallowed()
--> anyhow::Result<()> {
-    let allowed = [
-        WebSearchMode::Disabled,
-        WebSearchMode::Live,
-        WebSearchMode::Indexed,
-    ];
-    for preferred in [WebSearchMode::Live, WebSearchMode::Indexed] {
-        let web_search_mode = Constrained::new(preferred, move |candidate| {
-            if allowed.contains(candidate) {
-                Ok(())
-            } else {
-                Err(ConstraintError::InvalidValue {
-                    field_name: "web_search_mode",
-                    candidate: format!("{candidate:?}"),
-                    allowed: format!("{allowed:?}"),
-                    requirement_source: RequirementSource::Unknown,
-                })
-            }
-        })?;
-        let mode = resolve_web_search_mode_for_turn(
-            &web_search_mode,
-            /*web_search_mode_was_explicit*/ true,
-            &PermissionProfile::Disabled,
-            ProviderCapabilities {
-                external_web_access: false,
-                ..ProviderCapabilities::default()
-            },
-        );
-
-        assert_eq!(mode, WebSearchMode::Disabled);
-    }
-    Ok(())
-}
-
-#[test]
-fn web_search_mode_for_turn_respects_disabled_for_disabled_permissions() {
-    let web_search_mode = Constrained::allow_any(WebSearchMode::Disabled);
-    let mode = resolve_web_search_mode_for_turn(
-        &web_search_mode,
-        /*web_search_mode_was_explicit*/ true,
-        &PermissionProfile::Disabled,
-        ProviderCapabilities::default(),
-    );
-
-    assert_eq!(mode, WebSearchMode::Disabled);
-}
-
-#[test]
-fn web_search_mode_for_turn_falls_back_when_live_is_disallowed() -> anyhow::Result<()> {
-    let allowed = [WebSearchMode::Disabled, WebSearchMode::Cached];
-    let web_search_mode = Constrained::new(WebSearchMode::Cached, move |candidate| {
-        if allowed.contains(candidate) {
-            Ok(())
-        } else {
-            Err(ConstraintError::InvalidValue {
-                field_name: "web_search_mode",
-                candidate: format!("{candidate:?}"),
-                allowed: format!("{allowed:?}"),
-                requirement_source: RequirementSource::Unknown,
-            })
-        }
-    })?;
-    let mode = resolve_web_search_mode_for_turn(
-        &web_search_mode,
-        /*web_search_mode_was_explicit*/ true,
-        &PermissionProfile::Disabled,
-        ProviderCapabilities::default(),
-    );
-
-    assert_eq!(mode, WebSearchMode::Cached);
-    Ok(())
-}
-
-#[test]
-fn web_search_mode_for_turn_does_not_implicitly_select_indexed() -> anyhow::Result<()> {
-    let allowed = [
-        WebSearchMode::Disabled,
-        WebSearchMode::Cached,
-        WebSearchMode::Indexed,
-    ];
-    let web_search_mode = Constrained::new(WebSearchMode::Cached, move |candidate| {
-        if allowed.contains(candidate) {
-            Ok(())
-        } else {
-            Err(ConstraintError::InvalidValue {
-                field_name: "web_search_mode",
-                candidate: format!("{candidate:?}"),
-                allowed: format!("{allowed:?}"),
-                requirement_source: RequirementSource::Unknown,
-            })
-        }
-    })?;
-    let mode = resolve_web_search_mode_for_turn(
-        &web_search_mode,
-        /*web_search_mode_was_explicit*/ true,
-        &PermissionProfile::Disabled,
-        ProviderCapabilities::default(),
-    );
-
-    assert_eq!(mode, WebSearchMode::Cached);
-    Ok(())
-}
-
-#[tokio::test]
-async fn project_profiles_are_ignored() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let workspace = TempDir::new()?;
-    let workspace_key = workspace.path().to_string_lossy().replace('\\', "\\\\");
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        format!(
-            r#"
-[projects."{workspace_key}"]
-trust_level = "trusted"
-"#,
-        ),
-    )?;
-    let project_config_dir = workspace.path().join(".codex");
-    std::fs::create_dir_all(&project_config_dir)?;
-    std::fs::write(
-        project_config_dir.join(CONFIG_TOML_FILE),
-        r#"
-profile = "project"
-
-[profiles.project]
-model = "gpt-project-local"
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .harness_overrides(ConfigOverrides {
-            cwd: Some(workspace.path().to_path_buf()),
-            ..Default::default()
-        })
-        .build()
-        .await?;
-
-    assert_eq!(config.model, None);
-    assert!(
-        config.startup_warnings.iter().any(|warning| {
-            warning.contains("profile")
-                && warning.contains("profiles")
-                && warning.contains(
-                    "If you want these settings to apply, manually set them in your user-level config.toml."
-                )
-        }),
-        "expected warning for ignored project-local profile keys: {:?}",
-        config.startup_warnings
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn feature_table_overrides_legacy_flags() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let mut entries = BTreeMap::new();
-    entries.insert("apply_patch_freeform".to_string(), false);
-    let cfg = ConfigToml {
-        features: Some(FeaturesToml::from(entries)),
-        ..Default::default()
-    };
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert!(!config.features.enabled(Feature::ApplyPatchFreeform));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn legacy_toggles_map_to_features() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cfg = ConfigToml {
-        experimental_use_unified_exec_tool: Some(true),
-        ..Default::default()
-    };
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert!(config.features.enabled(Feature::UnifiedExec));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn legacy_unified_exec_disable_flags_do_not_disable_command_execution() -> std::io::Result<()>
-{
-    for cfg in [
-        ConfigToml {
-            features: Some(FeaturesToml::from(BTreeMap::from([(
-                "unified_exec".to_string(),
-                false,
-            )]))),
-            ..Default::default()
-        },
-        ConfigToml {
-            experimental_use_unified_exec_tool: Some(false),
-            ..Default::default()
-        },
-    ] {
-        let codex_home = TempDir::new()?;
-        let mut config = Config::load_from_base_config_with_overrides(
-            cfg,
-            ConfigOverrides::default(),
-            codex_home.abs(),
-        )
-        .await?;
-
-        assert!(config.features.enabled(Feature::UnifiedExec));
-        assert!(config.features.enabled(Feature::ShellTool));
-
-        config
-            .features
-            .disable(Feature::UnifiedExec)
-            .expect("legacy unified-exec toggle should normalize successfully");
-        assert!(config.features.enabled(Feature::UnifiedExec));
-
-        config
-            .features
-            .disable(Feature::ShellTool)
-            .expect("shell tool should remain independently configurable");
-        assert!(!config.features.enabled(Feature::ShellTool));
-        assert!(config.features.enabled(Feature::UnifiedExec));
-    }
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn responses_websocket_features_do_not_change_wire_api() -> std::io::Result<()> {
-    for feature_key in ["responses_websockets", "responses_websockets_v2"] {
-        let codex_home = TempDir::new()?;
-        let mut entries = BTreeMap::new();
-        entries.insert(feature_key.to_string(), true);
-        let cfg = ConfigToml {
-            features: Some(FeaturesToml::from(entries)),
-            ..Default::default()
-        };
-
-        let config = Config::load_from_base_config_with_overrides(
-            cfg,
-            ConfigOverrides::default(),
-            codex_home.abs(),
-        )
-        .await?;
-
-        assert_eq!(config.model_provider.wire_api, WireApi::Responses);
-    }
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn config_honors_explicit_file_oauth_store_mode() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cfg = ConfigToml {
-        mcp_oauth_credentials_store: Some(OAuthCredentialsStoreMode::File),
-        ..Default::default()
-    };
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.mcp_oauth_credentials_store_mode,
-        OAuthCredentialsStoreMode::File,
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn managed_config_overrides_oauth_store_mode() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-    let managed_path = codex_home.path().join("managed_config.toml");
-    let config_path = codex_home.path().join(CONFIG_TOML_FILE);
-
-    std::fs::write(&config_path, "mcp_oauth_credentials_store = \"file\"\n")?;
-    std::fs::write(&managed_path, "mcp_oauth_credentials_store = \"keyring\"\n")?;
-
-    let overrides = LoaderOverrides::with_managed_config_path_for_tests(managed_path.clone());
-
-    let cwd = codex_home.path().abs();
-    let config_layer_stack = load_config_layers_state(
-        LOCAL_FS.as_ref(),
-        codex_home.path(),
-        Some(cwd),
-        &Vec::new(),
-        overrides,
-        &codex_config::NoopThreadConfigLoader,
-    )
-    .await?;
-    let cfg =
-        deserialize_config_toml_with_base(config_layer_stack.effective_config(), codex_home.path())
-            .map_err(|e| {
-                tracing::error!("Failed to deserialize overridden config: {e}");
-                e
-            })?;
-    assert_eq!(
-        cfg.mcp_oauth_credentials_store,
-        Some(OAuthCredentialsStoreMode::Keyring),
-    );
-
-    let final_config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-    assert_eq!(
-        final_config.mcp_oauth_credentials_store_mode,
-        resolve_mcp_oauth_credentials_store_mode(
-            OAuthCredentialsStoreMode::Keyring,
-            env!("CARGO_PKG_VERSION"),
-        ),
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_global_mcp_servers_returns_empty_if_missing() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let servers = load_global_mcp_servers(codex_home.path()).await?;
-    assert!(servers.is_empty());
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn replace_mcp_servers_round_trips_entries() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-    let expected_cwd = LegacyAppPathString::from_path(codex_home.path());
-
-    let mut servers = BTreeMap::new();
-    servers.insert(
-        "docs".to_string(),
-        McpServerConfig {
-            auth: Default::default(),
-            transport: McpServerTransportConfig::Stdio {
-                command: "echo".to_string(),
-                args: vec!["hello".to_string()],
-                env: None,
-                env_vars: Vec::new(),
-                cwd: Some(expected_cwd.clone()),
-            },
-            environment_id: "remote".to_string(),
-            enabled: true,
-            required: false,
-            startup_readiness: Default::default(),
-            supports_parallel_tool_calls: false,
-            tool_input_schema_max_bytes: std::num::NonZeroUsize::new(8_000),
-            omit_tools_from: None,
-            disabled_reason: None,
-            startup_timeout_sec: Some(Duration::from_secs(3)),
-            tool_timeout_sec: Some(Duration::from_secs(5)),
-            default_tools_approval_mode: None,
-            enabled_tools: None,
-            disabled_tools: None,
-            scopes: None,
-            oauth: None,
-            oauth_resource: None,
-            tools: HashMap::new(),
-        },
-    );
-
-    apply_blocking(
-        codex_home.path(),
-        &[ConfigEdit::ReplaceMcpServers(servers.clone())],
-    )?;
-
-    let loaded = load_global_mcp_servers(codex_home.path()).await?;
-    assert_eq!(loaded.len(), 1);
-    let docs = loaded.get("docs").expect("docs entry");
-    match &docs.transport {
-        McpServerTransportConfig::Stdio {
-            command,
-            args,
-            env,
-            env_vars,
-            cwd,
-        } => {
-            assert_eq!(command, "echo");
-            assert_eq!(args, &vec!["hello".to_string()]);
-            assert!(env.is_none());
-            assert!(env_vars.is_empty());
-            assert_eq!(cwd, &Some(expected_cwd));
-        }
-        other => panic!("unexpected transport {other:?}"),
-    }
-    assert_eq!(docs.startup_timeout_sec, Some(Duration::from_secs(3)));
-    assert_eq!(docs.tool_timeout_sec, Some(Duration::from_secs(5)));
-    assert_eq!(docs.environment_id, "remote");
-    assert_eq!(
-        docs.tool_input_schema_max_bytes,
-        std::num::NonZeroUsize::new(8_000)
-    );
-    assert!(docs.enabled);
-
-    let empty = BTreeMap::new();
-    apply_blocking(
-        codex_home.path(),
-        &[ConfigEdit::ReplaceMcpServers(empty.clone())],
-    )?;
-    let loaded = load_global_mcp_servers(codex_home.path()).await?;
-    assert!(loaded.is_empty());
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn managed_config_wins_over_cli_overrides() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-    let managed_path = codex_home.path().join("managed_config.toml");
-
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        "model = \"base\"\n",
-    )?;
-    std::fs::write(&managed_path, "model = \"managed_config\"\n")?;
-
-    let overrides = LoaderOverrides::with_managed_config_path_for_tests(managed_path);
-
-    let cwd = codex_home.path().abs();
-    let config_layer_stack = load_config_layers_state(
-        LOCAL_FS.as_ref(),
-        codex_home.path(),
-        Some(cwd),
-        &[("model".to_string(), TomlValue::String("cli".to_string()))],
-        overrides,
-        &codex_config::NoopThreadConfigLoader,
-    )
-    .await?;
-
-    let cfg =
-        deserialize_config_toml_with_base(config_layer_stack.effective_config(), codex_home.path())
-            .map_err(|e| {
-                tracing::error!("Failed to deserialize overridden config: {e}");
-                e
-            })?;
-
-    assert_eq!(cfg.model.as_deref(), Some("managed_config"));
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_global_mcp_servers_accepts_legacy_ms_field() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-    let config_path = codex_home.path().join(CONFIG_TOML_FILE);
-
-    std::fs::write(
-        &config_path,
-        r#"
-[mcp_servers]
-[mcp_servers.docs]
-command = "echo"
-startup_timeout_ms = 2500
-"#,
-    )?;
-
-    let servers = load_global_mcp_servers(codex_home.path()).await?;
-    let docs = servers.get("docs").expect("docs entry");
-    assert_eq!(docs.startup_timeout_sec, Some(Duration::from_millis(2500)));
-
-    Ok(())
-}
-
-#[test]
-fn mcp_servers_toml_parses_per_tool_approval_overrides() {
-    let config = toml::from_str::<ConfigToml>(
-        r#"
-[mcp_servers.docs]
-command = "docs-server"
-name = "Docs"
-default_tools_approval_mode = "prompt"
-
-[mcp_servers.docs.tools.search]
-approval_mode = "approve"
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-    let server = config
-        .mcp_servers
-        .get("docs")
-        .expect("docs server config exists");
-
-    assert_eq!(
-        server.default_tools_approval_mode,
-        Some(AppToolApproval::Prompt)
-    );
-
-    assert_eq!(
-        server.tools.get("search"),
-        Some(&McpServerToolConfig {
-            approval_mode: Some(AppToolApproval::Approve),
-            ..Default::default()
-        })
-    );
-}
-
-#[test]
-fn mcp_servers_toml_ignores_unknown_server_fields() {
-    let config = toml::from_str::<ConfigToml>(
-        r#"
-[mcp_servers.docs]
-command = "docs-server"
-trust_level = "trusted"
-"#,
-    )
-    .expect("unknown MCP server fields should be ignored");
-
-    assert_eq!(
-        config.mcp_servers.get("docs"),
-        Some(&stdio_mcp("docs-server"))
-    );
-}
-
-#[test]
-fn mcp_servers_toml_parses_tool_approval_override_for_reserved_name() {
-    let config = toml::from_str::<ConfigToml>(
-        r#"
-[mcp_servers.docs]
-command = "docs-server"
-
-[mcp_servers.docs.tools.command]
-approval_mode = "approve"
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-    let tool = config
-        .mcp_servers
-        .get("docs")
-        .and_then(|server| server.tools.get("command"))
-        .expect("docs/command tool config exists");
-
-    assert_eq!(
-        tool,
-        &McpServerToolConfig {
-            approval_mode: Some(AppToolApproval::Approve),
-            ..Default::default()
-        }
-    );
-}
-
-#[test]
-fn desktop_toml_round_trips_opaque_nested_values() -> anyhow::Result<()> {
-    let parsed = toml::from_str::<ConfigToml>(
-        r#"
-[desktop]
-appearanceTheme = "dark"
-selected-avatar-id = "codex"
-recentViews = ["threads", "settings"]
-
-[desktop.workspace]
-collapsed = true
-width = 320
-pane = { selected = "console", expanded = false }
-"#,
-    )?;
-
-    let desktop = parsed
-        .desktop
-        .as_ref()
-        .expect("desktop settings should deserialize");
-    assert_eq!(
-        desktop.get("appearanceTheme"),
-        Some(&serde_json::json!("dark"))
-    );
-    assert_eq!(
-        desktop.get("selected-avatar-id"),
-        Some(&serde_json::json!("codex"))
-    );
-    assert_eq!(
-        desktop.get("recentViews"),
-        Some(&serde_json::json!(["threads", "settings"]))
-    );
-    assert_eq!(
-        desktop.get("workspace"),
-        Some(&serde_json::json!({
-            "collapsed": true,
-            "width": 320,
-            "pane": {
-                "selected": "console",
-                "expanded": false,
-            },
-        }))
-    );
-
-    let serialized = toml::to_string(&parsed)?;
-    let reparsed = toml::from_str::<ConfigToml>(&serialized)?;
-    assert_eq!(reparsed.desktop, parsed.desktop);
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn to_mcp_config_preserves_apps_feature_from_config() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let mut config = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-    let plugins_manager =
-        plugins_manager_for_config(&config, auth_manager_from_optional_auth(/*auth*/ None));
-
-    config.apps_mcp_product_sku = Some("tpp".to_string());
-    let mcp_config = config.to_mcp_config(&plugins_manager).await;
-    assert!(mcp_config.apps_enabled);
-    assert_eq!(mcp_config.apps_mcp_product_sku.as_deref(), Some("tpp"));
-
-    let _ = config.features.disable(Feature::Apps);
-    let mcp_config = config.to_mcp_config(&plugins_manager).await;
-    assert!(!mcp_config.apps_enabled);
-
-    let _ = config.features.enable(Feature::Apps);
-    let mcp_config = config.to_mcp_config(&plugins_manager).await;
-    assert!(mcp_config.apps_enabled);
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn to_mcp_config_flows_mcp_tool_prefix_from_feature() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let mut config = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-    let plugins_manager =
-        plugins_manager_for_config(&config, auth_manager_from_optional_auth(/*auth*/ None));
-
-    let mcp_config = config.to_mcp_config(&plugins_manager).await;
-    assert!(mcp_config.prefix_mcp_tool_names);
-    assert!(mcp_config.non_prefixed_mcp_tool_servers.is_empty());
-
-    let _ = config.features.enable(Feature::NonPrefixedMcpToolNames);
-    let mcp_config = config.to_mcp_config(&plugins_manager).await;
-    assert!(!mcp_config.prefix_mcp_tool_names);
-    assert!(mcp_config.non_prefixed_mcp_tool_servers.is_empty());
-
-    config.non_prefixed_mcp_tool_servers = Some(vec!["history".to_string(), "notes".to_string()]);
-    let mcp_config = config.to_mcp_config(&plugins_manager).await;
-    assert!(mcp_config.prefix_mcp_tool_names);
-    assert_eq!(
-        mcp_config.non_prefixed_mcp_tool_servers,
-        vec!["history".to_string(), "notes".to_string()]
-    );
-
-    let _ = config.features.disable(Feature::NonPrefixedMcpToolNames);
-    let mcp_config = config.to_mcp_config(&plugins_manager).await;
-    assert!(mcp_config.prefix_mcp_tool_names);
-    assert!(mcp_config.non_prefixed_mcp_tool_servers.is_empty());
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn to_mcp_config_flows_independent_mcp_2026_features() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let mut config = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-    let plugins_manager =
-        plugins_manager_for_config(&config, auth_manager_from_optional_auth(/*auth*/ None));
-
-    let mcp_config = config.to_mcp_config(&plugins_manager).await;
-    assert_eq!(
-        (
-            mcp_config.client.protocol_mode,
-            mcp_config.host_owned_apps_protocol_mode,
-        ),
-        (
-            codex_mcp::McpProtocolMode::Legacy,
-            codex_mcp::McpProtocolMode::Legacy,
-        )
-    );
-
-    let _ = config.features.enable(Feature::Mcp20260728);
-    let mcp_config = config.to_mcp_config(&plugins_manager).await;
-    assert_eq!(
-        (
-            mcp_config.client.protocol_mode,
-            mcp_config.host_owned_apps_protocol_mode,
-        ),
-        (
-            codex_mcp::McpProtocolMode::V20260728,
-            codex_mcp::McpProtocolMode::Legacy,
-        )
-    );
-
-    let _ = config.features.disable(Feature::Mcp20260728);
-    let _ = config.features.enable(Feature::CodexAppsMcp20260728);
-    let mcp_config = config.to_mcp_config(&plugins_manager).await;
-    assert_eq!(
-        (
-            mcp_config.client.protocol_mode,
-            mcp_config.host_owned_apps_protocol_mode,
-        ),
-        (
-            codex_mcp::McpProtocolMode::Legacy,
-            codex_mcp::McpProtocolMode::V20260728,
-        )
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn to_mcp_config_preserves_auth_elicitation_feature_from_config() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let mut config = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-    let plugins_manager =
-        plugins_manager_for_config(&config, auth_manager_from_optional_auth(/*auth*/ None));
-
-    let mcp_config = config.to_mcp_config(&plugins_manager).await;
-    assert_eq!(
-        mcp_config.client.client_elicitation_capability,
-        ElicitationCapability::new()
-            .with_form(FormElicitationCapability::new())
-            .with_url(UrlElicitationCapability::new())
-    );
-
-    let _ = config.features.disable(Feature::AuthElicitation);
-    let mcp_config = config.to_mcp_config(&plugins_manager).await;
-    assert_eq!(
-        mcp_config.client.client_elicitation_capability,
-        ElicitationCapability::default()
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_global_mcp_servers_rejects_inline_bearer_token() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-    let config_path = codex_home.path().join(CONFIG_TOML_FILE);
-
-    std::fs::write(
-        &config_path,
-        r#"
-[mcp_servers.docs]
-url = "https://example.com/mcp"
-bearer_token = "secret"
-"#,
-    )?;
-
-    let err = load_global_mcp_servers(codex_home.path())
-        .await
-        .expect_err("bearer_token entries should be rejected");
-
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidData);
-    assert!(err.to_string().contains("bearer_token"));
-    assert!(err.to_string().contains("bearer_token_env_var"));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn replace_mcp_servers_serializes_env_sorted() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let servers = BTreeMap::from([(
-        "docs".to_string(),
-        McpServerConfig {
-            auth: Default::default(),
-            transport: McpServerTransportConfig::Stdio {
-                command: "docs-server".to_string(),
-                args: vec!["--verbose".to_string()],
-                env: Some(HashMap::from([
-                    ("ZIG_VAR".to_string(), "3".to_string()),
-                    ("ALPHA_VAR".to_string(), "1".to_string()),
-                ])),
-                env_vars: Vec::new(),
-                cwd: None,
-            },
-            environment_id: codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID.to_string(),
-            enabled: true,
-            required: false,
-            startup_readiness: Default::default(),
-            supports_parallel_tool_calls: false,
-            tool_input_schema_max_bytes: None,
-            omit_tools_from: None,
-            disabled_reason: None,
-            startup_timeout_sec: None,
-            tool_timeout_sec: None,
-            default_tools_approval_mode: None,
-            enabled_tools: None,
-            disabled_tools: None,
-            scopes: None,
-            oauth: None,
-            oauth_resource: None,
-            tools: HashMap::new(),
-        },
-    )]);
-
-    apply_blocking(
-        codex_home.path(),
-        &[ConfigEdit::ReplaceMcpServers(servers.clone())],
-    )?;
-
-    let config_path = codex_home.path().join(CONFIG_TOML_FILE);
-    let serialized = std::fs::read_to_string(&config_path)?;
-    assert_eq!(
-        serialized,
-        r#"[mcp_servers.docs]
-command = "docs-server"
-args = ["--verbose"]
-
-[mcp_servers.docs.env]
-ALPHA_VAR = "1"
-ZIG_VAR = "3"
-"#
-    );
-
-    let loaded = load_global_mcp_servers(codex_home.path()).await?;
-    let docs = loaded.get("docs").expect("docs entry");
-    match &docs.transport {
-        McpServerTransportConfig::Stdio {
-            command,
-            args,
-            env,
-            env_vars,
-            cwd,
-        } => {
-            assert_eq!(command, "docs-server");
-            assert_eq!(args, &vec!["--verbose".to_string()]);
-            let env = env
-                .as_ref()
-                .expect("env should be preserved for stdio transport");
-            assert_eq!(env.get("ALPHA_VAR"), Some(&"1".to_string()));
-            assert_eq!(env.get("ZIG_VAR"), Some(&"3".to_string()));
-            assert!(env_vars.is_empty());
-            assert!(cwd.is_none());
-        }
-        other => panic!("unexpected transport {other:?}"),
-    }
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn replace_mcp_servers_serializes_env_vars() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let servers = BTreeMap::from([(
-        "docs".to_string(),
-        McpServerConfig {
-            auth: Default::default(),
-            transport: McpServerTransportConfig::Stdio {
-                command: "docs-server".to_string(),
-                args: Vec::new(),
-                env: None,
-                env_vars: vec!["ALPHA".into(), "BETA".into()],
-                cwd: None,
-            },
-            environment_id: codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID.to_string(),
-            enabled: true,
-            required: false,
-            startup_readiness: Default::default(),
-            supports_parallel_tool_calls: false,
-            tool_input_schema_max_bytes: None,
-            omit_tools_from: None,
-            disabled_reason: None,
-            startup_timeout_sec: None,
-            tool_timeout_sec: None,
-            default_tools_approval_mode: None,
-            enabled_tools: None,
-            disabled_tools: None,
-            scopes: None,
-            oauth: None,
-            oauth_resource: None,
-            tools: HashMap::new(),
-        },
-    )]);
-
-    apply_blocking(
-        codex_home.path(),
-        &[ConfigEdit::ReplaceMcpServers(servers.clone())],
-    )?;
-
-    let config_path = codex_home.path().join(CONFIG_TOML_FILE);
-    let serialized = std::fs::read_to_string(&config_path)?;
-    assert!(
-        serialized.contains(r#"env_vars = ["ALPHA", "BETA"]"#),
-        "serialized config missing env_vars field:\n{serialized}"
-    );
-
-    let loaded = load_global_mcp_servers(codex_home.path()).await?;
-    let docs = loaded.get("docs").expect("docs entry");
-    match &docs.transport {
-        McpServerTransportConfig::Stdio { env_vars, .. } => {
-            assert_eq!(env_vars, &vec!["ALPHA".into(), "BETA".into()]);
-        }
-        other => panic!("unexpected transport {other:?}"),
-    }
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn replace_mcp_servers_serializes_sourced_env_vars() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let servers = BTreeMap::from([(
-        "docs".to_string(),
-        McpServerConfig {
-            auth: Default::default(),
-            transport: McpServerTransportConfig::Stdio {
-                command: "docs-server".to_string(),
-                args: Vec::new(),
-                env: None,
-                env_vars: vec![
-                    "LEGACY".into(),
-                    McpServerEnvVar::Config {
-                        name: "REMOTE_TOKEN".to_string(),
-                        source: Some("remote".to_string()),
-                    },
-                ],
-                cwd: None,
-            },
-            environment_id: codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID.to_string(),
-            enabled: true,
-            required: false,
-            startup_readiness: Default::default(),
-            supports_parallel_tool_calls: false,
-            tool_input_schema_max_bytes: None,
-            omit_tools_from: None,
-            disabled_reason: None,
-            startup_timeout_sec: None,
-            tool_timeout_sec: None,
-            default_tools_approval_mode: None,
-            enabled_tools: None,
-            disabled_tools: None,
-            scopes: None,
-            oauth: None,
-            oauth_resource: None,
-            tools: HashMap::new(),
-        },
-    )]);
-
-    apply_blocking(
-        codex_home.path(),
-        &[ConfigEdit::ReplaceMcpServers(servers.clone())],
-    )?;
-
-    let config_path = codex_home.path().join(CONFIG_TOML_FILE);
-    let serialized = std::fs::read_to_string(&config_path)?;
-    assert!(
-        serialized
-            .contains(r#"env_vars = ["LEGACY", { name = "REMOTE_TOKEN", source = "remote" }]"#),
-        "serialized config missing sourced env_vars field:\n{serialized}"
-    );
-
-    let loaded = load_global_mcp_servers(codex_home.path()).await?;
-    assert_eq!(loaded, servers);
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn replace_mcp_servers_serializes_cwd() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let cwd_path = PathBuf::from("/tmp/codex-mcp");
-    let cwd = LegacyAppPathString::from_path(&cwd_path);
-    let servers = BTreeMap::from([(
-        "docs".to_string(),
-        McpServerConfig {
-            auth: Default::default(),
-            transport: McpServerTransportConfig::Stdio {
-                command: "docs-server".to_string(),
-                args: Vec::new(),
-                env: None,
-                env_vars: Vec::new(),
-                cwd: Some(cwd.clone()),
-            },
-            environment_id: codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID.to_string(),
-            enabled: true,
-            required: false,
-            startup_readiness: Default::default(),
-            supports_parallel_tool_calls: false,
-            tool_input_schema_max_bytes: None,
-            omit_tools_from: None,
-            disabled_reason: None,
-            startup_timeout_sec: None,
-            tool_timeout_sec: None,
-            default_tools_approval_mode: None,
-            enabled_tools: None,
-            disabled_tools: None,
-            scopes: None,
-            oauth: None,
-            oauth_resource: None,
-            tools: HashMap::new(),
-        },
-    )]);
-
-    apply_blocking(
-        codex_home.path(),
-        &[ConfigEdit::ReplaceMcpServers(servers.clone())],
-    )?;
-
-    let config_path = codex_home.path().join(CONFIG_TOML_FILE);
-    let serialized = std::fs::read_to_string(&config_path)?;
-    assert!(
-        serialized.contains(r#"cwd = "/tmp/codex-mcp""#),
-        "serialized config missing cwd field:\n{serialized}"
-    );
-
-    let loaded = load_global_mcp_servers(codex_home.path()).await?;
-    let docs = loaded.get("docs").expect("docs entry");
-    match &docs.transport {
-        McpServerTransportConfig::Stdio { cwd, .. } => {
-            assert_eq!(cwd, &Some(LegacyAppPathString::from_path(&cwd_path)));
-        }
-        other => panic!("unexpected transport {other:?}"),
-    }
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn replace_mcp_servers_streamable_http_serializes_bearer_token() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let servers = BTreeMap::from([(
-        "docs".to_string(),
-        McpServerConfig {
-            auth: Default::default(),
-            transport: McpServerTransportConfig::StreamableHttp {
-                url: "https://example.com/mcp".to_string(),
-                bearer_token_env_var: Some("MCP_TOKEN".to_string()),
-                http_headers: None,
-                env_http_headers: None,
-                http_headers_helper: None,
-                http_headers_helper_env_vars: None,
-            },
-            environment_id: codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID.to_string(),
-            enabled: true,
-            required: false,
-            startup_readiness: Default::default(),
-            supports_parallel_tool_calls: false,
-            tool_input_schema_max_bytes: None,
-            omit_tools_from: None,
-            disabled_reason: None,
-            startup_timeout_sec: Some(Duration::from_secs(2)),
-            tool_timeout_sec: None,
-            default_tools_approval_mode: None,
-            enabled_tools: None,
-            disabled_tools: None,
-            scopes: None,
-            oauth: None,
-            oauth_resource: None,
-            tools: HashMap::new(),
-        },
-    )]);
-
-    apply_blocking(
-        codex_home.path(),
-        &[ConfigEdit::ReplaceMcpServers(servers.clone())],
-    )?;
-
-    let config_path = codex_home.path().join(CONFIG_TOML_FILE);
-    let serialized = std::fs::read_to_string(&config_path)?;
-    assert_eq!(
-        serialized,
-        r#"[mcp_servers.docs]
-url = "https://example.com/mcp"
-bearer_token_env_var = "MCP_TOKEN"
-startup_timeout_sec = 2.0
-"#
-    );
-
-    let loaded = load_global_mcp_servers(codex_home.path()).await?;
-    let docs = loaded.get("docs").expect("docs entry");
-    match &docs.transport {
-        McpServerTransportConfig::StreamableHttp {
-            url,
-            bearer_token_env_var,
-            http_headers,
-            env_http_headers,
-            ..
-        } => {
-            assert_eq!(url, "https://example.com/mcp");
-            assert_eq!(bearer_token_env_var.as_deref(), Some("MCP_TOKEN"));
-            assert!(http_headers.is_none());
-            assert!(env_http_headers.is_none());
-        }
-        other => panic!("unexpected transport {other:?}"),
-    }
-    assert_eq!(docs.startup_timeout_sec, Some(Duration::from_secs(2)));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn replace_mcp_servers_streamable_http_serializes_custom_headers() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let servers = BTreeMap::from([(
-        "docs".to_string(),
-        McpServerConfig {
-            auth: Default::default(),
-            transport: McpServerTransportConfig::StreamableHttp {
-                url: "https://example.com/mcp".to_string(),
-                bearer_token_env_var: Some("MCP_TOKEN".to_string()),
-                http_headers: Some(HashMap::from([("X-Doc".to_string(), "42".to_string())])),
-                env_http_headers: Some(HashMap::from([(
-                    "X-Auth".to_string(),
-                    "DOCS_AUTH".to_string(),
-                )])),
-                http_headers_helper: None,
-                http_headers_helper_env_vars: None,
-            },
-            environment_id: codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID.to_string(),
-            enabled: true,
-            required: false,
-            startup_readiness: Default::default(),
-            supports_parallel_tool_calls: false,
-            tool_input_schema_max_bytes: None,
-            omit_tools_from: None,
-            disabled_reason: None,
-            startup_timeout_sec: Some(Duration::from_secs(2)),
-            tool_timeout_sec: None,
-            default_tools_approval_mode: None,
-            enabled_tools: None,
-            disabled_tools: None,
-            scopes: None,
-            oauth: None,
-            oauth_resource: None,
-            tools: HashMap::new(),
-        },
-    )]);
-    apply_blocking(
-        codex_home.path(),
-        &[ConfigEdit::ReplaceMcpServers(servers.clone())],
-    )?;
-
-    let config_path = codex_home.path().join(CONFIG_TOML_FILE);
-    let serialized = std::fs::read_to_string(&config_path)?;
-    assert_eq!(
-        serialized,
-        r#"[mcp_servers.docs]
-url = "https://example.com/mcp"
-bearer_token_env_var = "MCP_TOKEN"
-startup_timeout_sec = 2.0
-
-[mcp_servers.docs.http_headers]
-X-Doc = "42"
-
-[mcp_servers.docs.env_http_headers]
-X-Auth = "DOCS_AUTH"
-"#
-    );
-
-    let loaded = load_global_mcp_servers(codex_home.path()).await?;
-    let docs = loaded.get("docs").expect("docs entry");
-    match &docs.transport {
-        McpServerTransportConfig::StreamableHttp {
-            http_headers,
-            env_http_headers,
-            ..
-        } => {
-            assert_eq!(
-                http_headers,
-                &Some(HashMap::from([("X-Doc".to_string(), "42".to_string())]))
-            );
-            assert_eq!(
-                env_http_headers,
-                &Some(HashMap::from([(
-                    "X-Auth".to_string(),
-                    "DOCS_AUTH".to_string()
-                )]))
-            );
-        }
-        other => panic!("unexpected transport {other:?}"),
-    }
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn replace_mcp_servers_streamable_http_removes_optional_sections() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let config_path = codex_home.path().join(CONFIG_TOML_FILE);
-
-    let mut servers = BTreeMap::from([(
-        "docs".to_string(),
-        McpServerConfig {
-            auth: Default::default(),
-            transport: McpServerTransportConfig::StreamableHttp {
-                url: "https://example.com/mcp".to_string(),
-                bearer_token_env_var: Some("MCP_TOKEN".to_string()),
-                http_headers: Some(HashMap::from([("X-Doc".to_string(), "42".to_string())])),
-                env_http_headers: Some(HashMap::from([(
-                    "X-Auth".to_string(),
-                    "DOCS_AUTH".to_string(),
-                )])),
-                http_headers_helper: None,
-                http_headers_helper_env_vars: None,
-            },
-            environment_id: codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID.to_string(),
-            enabled: true,
-            required: false,
-            startup_readiness: Default::default(),
-            supports_parallel_tool_calls: false,
-            tool_input_schema_max_bytes: None,
-            omit_tools_from: None,
-            disabled_reason: None,
-            startup_timeout_sec: Some(Duration::from_secs(2)),
-            tool_timeout_sec: None,
-            default_tools_approval_mode: None,
-            enabled_tools: None,
-            disabled_tools: None,
-            scopes: None,
-            oauth: None,
-            oauth_resource: None,
-            tools: HashMap::new(),
-        },
-    )]);
-
-    apply_blocking(
-        codex_home.path(),
-        &[ConfigEdit::ReplaceMcpServers(servers.clone())],
-    )?;
-    let serialized_with_optional = std::fs::read_to_string(&config_path)?;
-    assert!(serialized_with_optional.contains("bearer_token_env_var = \"MCP_TOKEN\""));
-    assert!(serialized_with_optional.contains("[mcp_servers.docs.http_headers]"));
-    assert!(serialized_with_optional.contains("[mcp_servers.docs.env_http_headers]"));
-
-    servers.insert(
-        "docs".to_string(),
-        McpServerConfig {
-            auth: Default::default(),
-            transport: McpServerTransportConfig::StreamableHttp {
-                url: "https://example.com/mcp".to_string(),
-                bearer_token_env_var: None,
-                http_headers: None,
-                env_http_headers: None,
-                http_headers_helper: None,
-                http_headers_helper_env_vars: None,
-            },
-            environment_id: codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID.to_string(),
-            enabled: true,
-            required: false,
-            startup_readiness: Default::default(),
-            supports_parallel_tool_calls: false,
-            tool_input_schema_max_bytes: None,
-            omit_tools_from: None,
-            disabled_reason: None,
-            startup_timeout_sec: None,
-            tool_timeout_sec: None,
-            default_tools_approval_mode: None,
-            enabled_tools: None,
-            disabled_tools: None,
-            scopes: None,
-            oauth: None,
-            oauth_resource: None,
-            tools: HashMap::new(),
-        },
-    );
-    apply_blocking(
-        codex_home.path(),
-        &[ConfigEdit::ReplaceMcpServers(servers.clone())],
-    )?;
-
-    let serialized = std::fs::read_to_string(&config_path)?;
-    assert_eq!(
-        serialized,
-        r#"[mcp_servers.docs]
-url = "https://example.com/mcp"
-"#
-    );
-
-    let loaded = load_global_mcp_servers(codex_home.path()).await?;
-    let docs = loaded.get("docs").expect("docs entry");
-    match &docs.transport {
-        McpServerTransportConfig::StreamableHttp {
-            url,
-            bearer_token_env_var,
-            http_headers,
-            env_http_headers,
-            ..
-        } => {
-            assert_eq!(url, "https://example.com/mcp");
-            assert!(bearer_token_env_var.is_none());
-            assert!(http_headers.is_none());
-            assert!(env_http_headers.is_none());
-        }
-        other => panic!("unexpected transport {other:?}"),
-    }
-
-    assert!(docs.startup_timeout_sec.is_none());
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn replace_mcp_servers_streamable_http_isolates_headers_between_servers() -> anyhow::Result<()>
-{
-    let codex_home = TempDir::new()?;
-    let config_path = codex_home.path().join(CONFIG_TOML_FILE);
-
-    let servers = BTreeMap::from([
-        (
-            "docs".to_string(),
-            McpServerConfig {
-                auth: Default::default(),
-                transport: McpServerTransportConfig::StreamableHttp {
-                    url: "https://example.com/mcp".to_string(),
-                    bearer_token_env_var: Some("MCP_TOKEN".to_string()),
-                    http_headers: Some(HashMap::from([("X-Doc".to_string(), "42".to_string())])),
-                    env_http_headers: Some(HashMap::from([(
-                        "X-Auth".to_string(),
-                        "DOCS_AUTH".to_string(),
-                    )])),
-                    http_headers_helper: None,
-                    http_headers_helper_env_vars: None,
-                },
-                environment_id: codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID.to_string(),
-                enabled: true,
-                required: false,
-                startup_readiness: Default::default(),
-                supports_parallel_tool_calls: false,
-                tool_input_schema_max_bytes: None,
-                omit_tools_from: None,
-                disabled_reason: None,
-                startup_timeout_sec: Some(Duration::from_secs(2)),
-                tool_timeout_sec: None,
-                default_tools_approval_mode: None,
-                enabled_tools: None,
-                disabled_tools: None,
-                scopes: None,
-                oauth: None,
-                oauth_resource: None,
-                tools: HashMap::new(),
-            },
-        ),
-        (
-            "logs".to_string(),
-            McpServerConfig {
-                auth: Default::default(),
-                transport: McpServerTransportConfig::Stdio {
-                    command: "logs-server".to_string(),
-                    args: vec!["--follow".to_string()],
-                    env: None,
-                    env_vars: Vec::new(),
-                    cwd: None,
-                },
-                environment_id: codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID.to_string(),
-                enabled: true,
-                required: false,
-                startup_readiness: Default::default(),
-                supports_parallel_tool_calls: false,
-                tool_input_schema_max_bytes: None,
-                omit_tools_from: None,
-                disabled_reason: None,
-                startup_timeout_sec: None,
-                tool_timeout_sec: None,
-                default_tools_approval_mode: None,
-                enabled_tools: None,
-                disabled_tools: None,
-                scopes: None,
-                oauth: None,
-                oauth_resource: None,
-                tools: HashMap::new(),
-            },
-        ),
-    ]);
-
-    apply_blocking(
-        codex_home.path(),
-        &[ConfigEdit::ReplaceMcpServers(servers.clone())],
-    )?;
-
-    let serialized = std::fs::read_to_string(&config_path)?;
-    assert!(
-        serialized.contains("[mcp_servers.docs.http_headers]"),
-        "serialized config missing docs headers section:\n{serialized}"
-    );
-    assert!(
-        !serialized.contains("[mcp_servers.logs.http_headers]"),
-        "serialized config should not add logs headers section:\n{serialized}"
-    );
-    assert!(
-        !serialized.contains("[mcp_servers.logs.env_http_headers]"),
-        "serialized config should not add logs env headers section:\n{serialized}"
-    );
-    assert!(
-        !serialized.contains("mcp_servers.logs.bearer_token_env_var"),
-        "serialized config should not add bearer token to logs:\n{serialized}"
-    );
-
-    let loaded = load_global_mcp_servers(codex_home.path()).await?;
-    let docs = loaded.get("docs").expect("docs entry");
-    match &docs.transport {
-        McpServerTransportConfig::StreamableHttp {
-            http_headers,
-            env_http_headers,
-            ..
-        } => {
-            assert_eq!(
-                http_headers,
-                &Some(HashMap::from([("X-Doc".to_string(), "42".to_string())]))
-            );
-            assert_eq!(
-                env_http_headers,
-                &Some(HashMap::from([(
-                    "X-Auth".to_string(),
-                    "DOCS_AUTH".to_string()
-                )]))
-            );
-        }
-        other => panic!("unexpected transport {other:?}"),
-    }
-    let logs = loaded.get("logs").expect("logs entry");
-    match &logs.transport {
-        McpServerTransportConfig::Stdio { env, .. } => {
-            assert!(env.is_none());
-        }
-        other => panic!("unexpected transport {other:?}"),
-    }
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn replace_mcp_servers_serializes_disabled_flag() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let servers = BTreeMap::from([(
-        "docs".to_string(),
-        McpServerConfig {
-            auth: Default::default(),
-            transport: McpServerTransportConfig::Stdio {
-                command: "docs-server".to_string(),
-                args: Vec::new(),
-                env: None,
-                env_vars: Vec::new(),
-                cwd: None,
-            },
-            environment_id: codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID.to_string(),
-            enabled: false,
-            required: false,
-            startup_readiness: Default::default(),
-            supports_parallel_tool_calls: false,
-            tool_input_schema_max_bytes: None,
-            omit_tools_from: None,
-            disabled_reason: None,
-            startup_timeout_sec: None,
-            tool_timeout_sec: None,
-            default_tools_approval_mode: None,
-            enabled_tools: None,
-            disabled_tools: None,
-            scopes: None,
-            oauth: None,
-            oauth_resource: None,
-            tools: HashMap::new(),
-        },
-    )]);
-
-    apply_blocking(
-        codex_home.path(),
-        &[ConfigEdit::ReplaceMcpServers(servers.clone())],
-    )?;
-
-    let config_path = codex_home.path().join(CONFIG_TOML_FILE);
-    let serialized = std::fs::read_to_string(&config_path)?;
-    assert!(
-        serialized.contains("enabled = false"),
-        "serialized config missing disabled flag:\n{serialized}"
-    );
-
-    let loaded = load_global_mcp_servers(codex_home.path()).await?;
-    let docs = loaded.get("docs").expect("docs entry");
-    assert!(!docs.enabled);
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn replace_mcp_servers_serializes_required_flag() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let servers = BTreeMap::from([(
-        "docs".to_string(),
-        McpServerConfig {
-            auth: Default::default(),
-            transport: McpServerTransportConfig::Stdio {
-                command: "docs-server".to_string(),
-                args: Vec::new(),
-                env: None,
-                env_vars: Vec::new(),
-                cwd: None,
-            },
-            environment_id: codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID.to_string(),
-            enabled: true,
-            required: true,
-            startup_readiness: Default::default(),
-            supports_parallel_tool_calls: false,
-            tool_input_schema_max_bytes: None,
-            omit_tools_from: None,
-            disabled_reason: None,
-            startup_timeout_sec: None,
-            tool_timeout_sec: None,
-            default_tools_approval_mode: None,
-            enabled_tools: None,
-            disabled_tools: None,
-            scopes: None,
-            oauth: None,
-            oauth_resource: None,
-            tools: HashMap::new(),
-        },
-    )]);
-
-    apply_blocking(
-        codex_home.path(),
-        &[ConfigEdit::ReplaceMcpServers(servers.clone())],
-    )?;
-
-    let config_path = codex_home.path().join(CONFIG_TOML_FILE);
-    let serialized = std::fs::read_to_string(&config_path)?;
-    assert!(
-        serialized.contains("required = true"),
-        "serialized config missing required flag:\n{serialized}"
-    );
-
-    let loaded = load_global_mcp_servers(codex_home.path()).await?;
-    let docs = loaded.get("docs").expect("docs entry");
-    assert!(docs.required);
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn replace_mcp_servers_serializes_tool_filters() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let servers = BTreeMap::from([(
-        "docs".to_string(),
-        McpServerConfig {
-            auth: Default::default(),
-            transport: McpServerTransportConfig::Stdio {
-                command: "docs-server".to_string(),
-                args: Vec::new(),
-                env: None,
-                env_vars: Vec::new(),
-                cwd: None,
-            },
-            environment_id: codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID.to_string(),
-            enabled: true,
-            required: false,
-            startup_readiness: Default::default(),
-            supports_parallel_tool_calls: false,
-            tool_input_schema_max_bytes: None,
-            omit_tools_from: None,
-            disabled_reason: None,
-            startup_timeout_sec: None,
-            tool_timeout_sec: None,
-            default_tools_approval_mode: None,
-            enabled_tools: Some(vec!["allowed".to_string()]),
-            disabled_tools: Some(vec!["blocked".to_string()]),
-            scopes: None,
-            oauth: None,
-            oauth_resource: None,
-            tools: HashMap::new(),
-        },
-    )]);
-
-    apply_blocking(
-        codex_home.path(),
-        &[ConfigEdit::ReplaceMcpServers(servers.clone())],
-    )?;
-
-    let config_path = codex_home.path().join(CONFIG_TOML_FILE);
-    let serialized = std::fs::read_to_string(&config_path)?;
-    assert!(serialized.contains(r#"enabled_tools = ["allowed"]"#));
-    assert!(serialized.contains(r#"disabled_tools = ["blocked"]"#));
-
-    let loaded = load_global_mcp_servers(codex_home.path()).await?;
-    let docs = loaded.get("docs").expect("docs entry");
-    assert_eq!(
-        docs.enabled_tools.as_ref(),
-        Some(&vec!["allowed".to_string()])
-    );
-    assert_eq!(
-        docs.disabled_tools.as_ref(),
-        Some(&vec!["blocked".to_string()])
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn replace_mcp_servers_streamable_http_serializes_oauth_resource() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let servers = BTreeMap::from([(
-        "docs".to_string(),
-        McpServerConfig {
-            auth: Default::default(),
-            transport: McpServerTransportConfig::StreamableHttp {
-                url: "https://example.com/mcp".to_string(),
-                bearer_token_env_var: None,
-                http_headers: None,
-                env_http_headers: None,
-                http_headers_helper: None,
-                http_headers_helper_env_vars: None,
-            },
-            environment_id: codex_config::DEFAULT_MCP_SERVER_ENVIRONMENT_ID.to_string(),
-            enabled: true,
-            required: false,
-            startup_readiness: Default::default(),
-            supports_parallel_tool_calls: false,
-            tool_input_schema_max_bytes: None,
-            omit_tools_from: None,
-            disabled_reason: None,
-            startup_timeout_sec: None,
-            tool_timeout_sec: None,
-            default_tools_approval_mode: None,
-            enabled_tools: None,
-            disabled_tools: None,
-            scopes: None,
-            oauth: Some(McpServerOAuthConfig {
-                client_id: Some("eci-prd-pub-codex-123".to_string()),
-                callback_url: None,
-                callback_port: None,
-                ..Default::default()
-            }),
-            oauth_resource: Some("https://resource.example.com".to_string()),
-            tools: HashMap::new(),
-        },
-    )]);
-
-    apply_blocking(
-        codex_home.path(),
-        &[ConfigEdit::ReplaceMcpServers(servers.clone())],
-    )?;
-
-    let config_path = codex_home.path().join(CONFIG_TOML_FILE);
-    let serialized = std::fs::read_to_string(&config_path)?;
-    assert!(serialized.contains("[mcp_servers.docs.oauth]"));
-    assert!(serialized.contains(r#"client_id = "eci-prd-pub-codex-123""#));
-    assert!(serialized.contains(r#"oauth_resource = "https://resource.example.com""#));
-
-    let loaded = load_global_mcp_servers(codex_home.path()).await?;
-    let docs = loaded.get("docs").expect("docs entry");
-    assert_eq!(
-        docs.oauth_resource.as_deref(),
-        Some("https://resource.example.com")
-    );
-    assert_eq!(docs.oauth_client_id(), Some("eci-prd-pub-codex-123"));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn set_model_updates_defaults() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    ConfigEditsBuilder::new(codex_home.path())
-        .set_model(Some("gpt-5.4"), Some(ReasoningEffort::High))
-        .apply()
-        .await?;
-
-    let serialized = tokio::fs::read_to_string(codex_home.path().join(CONFIG_TOML_FILE)).await?;
-    let parsed: ConfigToml = toml::from_str(&serialized)?;
-
-    assert_eq!(parsed.model.as_deref(), Some("gpt-5.4"));
-    assert_eq!(parsed.model_reasoning_effort, Some(ReasoningEffort::High));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn for_config_writes_selected_user_config_file() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-    let base_config = codex_home.path().join(CONFIG_TOML_FILE);
-    let selected_config = codex_home.path().join("work.config.toml");
-    tokio::fs::write(&base_config, r#"model_provider = "openai""#).await?;
-    tokio::fs::write(&selected_config, r#"model = "gpt-old""#).await?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .loader_overrides(LoaderOverrides {
-            user_config_path: Some(selected_config.abs()),
-            user_config_profile: Some("work".parse().expect("profile-v2 name")),
-            ..LoaderOverrides::without_managed_config_for_tests()
-        })
-        .build()
-        .await?;
-
-    ConfigEditsBuilder::for_config(&config)
-        .set_model(Some("gpt-new"), Some(ReasoningEffort::High))
-        .apply()
-        .await?;
-
-    let selected_serialized = tokio::fs::read_to_string(&selected_config).await?;
-    let selected: ConfigToml = toml::from_str(&selected_serialized)?;
-    assert_eq!(selected.model.as_deref(), Some("gpt-new"));
-    assert_eq!(selected.model_reasoning_effort, Some(ReasoningEffort::High));
-    assert_eq!(
-        tokio::fs::read_to_string(&base_config).await?,
-        r#"model_provider = "openai""#
-    );
-
-    Ok(())
-}
-
-#[test]
-fn profile_v2_config_path_resolves_validated_names() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-    let profile_name: ProfileV2Name = "work".parse()?;
-    assert_eq!(
-        resolve_profile_v2_config_path(codex_home.path(), &profile_name),
-        codex_home.path().join("work.config.toml").abs()
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn set_model_overwrites_existing_model() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-    let config_path = codex_home.path().join(CONFIG_TOML_FILE);
-
-    tokio::fs::write(
-        &config_path,
-        r#"
-model = "gpt-5.4"
-model_reasoning_effort = "medium"
-
-[profiles.dev]
-model = "gpt-4.1"
-"#,
-    )
-    .await?;
-
-    ConfigEditsBuilder::new(codex_home.path())
-        .set_model(Some("o4-mini"), Some(ReasoningEffort::High))
-        .apply()
-        .await?;
-
-    let serialized = tokio::fs::read_to_string(config_path).await?;
-    let parsed: ConfigToml = toml::from_str(&serialized)?;
-
-    assert_eq!(parsed.model.as_deref(), Some("o4-mini"));
-    assert_eq!(parsed.model_reasoning_effort, Some(ReasoningEffort::High));
-    assert_eq!(
-        parsed
-            .profiles
-            .get("dev")
-            .and_then(|profile| profile.model.as_deref()),
-        Some("gpt-4.1"),
-    );
-
-    Ok(())
-}
-
-struct PrecedenceTestFixture {
-    cwd: TempDir,
-    codex_home: TempDir,
-    cfg: ConfigToml,
-}
-
-impl PrecedenceTestFixture {
-    fn cwd_path(&self) -> PathBuf {
-        self.cwd.path().to_path_buf()
-    }
-
-    fn codex_home(&self) -> AbsolutePathBuf {
-        self.codex_home.abs()
-    }
-}
-
-#[tokio::test]
-async fn cli_override_sets_compact_prompt() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let overrides = ConfigOverrides {
-        compact_prompt: Some("Use the compact override".to_string()),
-        ..Default::default()
-    };
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml::default(),
-        overrides,
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.compact_prompt.as_deref(),
-        Some("Use the compact override")
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn loads_compact_prompt_from_file() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let workspace = codex_home.path().join("workspace");
-    std::fs::create_dir_all(&workspace)?;
-
-    let prompt_path = workspace.join("compact_prompt.txt");
-    std::fs::write(&prompt_path, "  summarize differently  ")?;
-
-    let cfg = ConfigToml {
-        experimental_compact_prompt_file: Some(prompt_path.abs()),
-        ..Default::default()
-    };
-
-    let overrides = ConfigOverrides {
-        cwd: Some(workspace),
-        ..Default::default()
-    };
-
-    let config =
-        Config::load_from_base_config_with_overrides(cfg, overrides, codex_home.abs()).await?;
-
-    assert_eq!(
-        config.compact_prompt.as_deref(),
-        Some("summarize differently")
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_uses_requirements_guardian_policy_config() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let config_layer_stack = ConfigLayerStack::new(
-        Vec::new(),
-        Default::default(),
-        codex_config::ConfigRequirementsToml {
-            guardian_policy_config: Some(
-                "  Use the workspace-managed guardian policy.  ".to_string(),
-            ),
-            ..Default::default()
-        },
-    )
-    .map_err(std::io::Error::other)?;
-
-    let config = Config::load_config_with_layer_stack(
-        LOCAL_FS.as_ref(),
-        ConfigToml::default(),
-        ConfigOverrides {
-            cwd: Some(codex_home.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-        config_layer_stack,
-    )
-    .await?;
-
-    assert_eq!(
-        config.guardian_policy_config.as_deref(),
-        Some("Use the workspace-managed guardian policy.")
-    );
-
-    Ok(())
-}
-
-#[test_case::test_case("", "longer than four bytes", "also longer than four bytes", None; "uncapped")]
-#[test_case::test_case("max_instruction_tokens = 1", "éé", "abcd", None; "limit_per_prompt")]
-#[test_case::test_case("max_instruction_tokens = 1", "ééx", "abcd", Some("housekeeper.routing_instructions"); "routing_over_limit")]
-#[test_case::test_case("max_instruction_tokens = 1", "éé", "abcde", Some("reviewer.retrieval_instructions"); "retrieval_over_limit")]
-fn guardian_v3_validates_each_custom_prompt(
-    cap: &str,
-    routing: &str,
-    retrieval: &str,
-    oversized_field: Option<&str>,
-) {
-    let cfg: ConfigToml = toml::from_str(&format!(
-        r#"
-        [features.guardianv3]
-        {cap}
-        [features.guardianv3.housekeeper]
-        routing_instructions = "{routing}"
-        [features.guardianv3.reviewer]
-        retrieval_instructions = "{retrieval}"
-    "#
-    ))
-    .unwrap();
-    let result = resolve_guardian_v3_config(cfg.features.unwrap().guardianv3);
-    match oversized_field {
-        Some(field) => assert_eq!(
-            result.unwrap_err().to_string(),
-            format!(
-                "features.guardianv3.{field} is 2 estimated tokens, exceeding max_instruction_tokens = 1"
-            )
-        ),
-        None => assert!(result.unwrap().is_some()),
-    }
-}
-
-#[test]
-fn config_toml_deserializes_auto_review_policy() {
-    let cfg = toml::from_str::<ConfigToml>(
-        r#"
-[auto_review]
-policy = "Use the user-configured guardian policy."
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-
-    let auto_review = cfg.auto_review.as_ref().expect("auto-review config");
-    assert_eq!(
-        auto_review.policy.as_deref(),
-        Some("Use the user-configured guardian policy.")
-    );
-}
-
-#[test_case::test_case("", codex_protocol::TranscriptFormat::Line; "default_line")]
-#[test_case::test_case("[guardianv2]\ntranscript_mode = 'line'", codex_protocol::TranscriptFormat::Line; "explicit_line")]
-#[test_case::test_case("[guardianv2]\ntranscript_mode = 'json'", codex_protocol::TranscriptFormat::Json; "explicit_json")]
-#[test_case::test_case("[guardianv2]\nasync_classifier_mode = 'snapshot'", codex_protocol::TranscriptFormat::Line; "legacy_snapshot")]
-#[test_case::test_case("[guardianv2]\nasync_classifier_mode = 'conversation'", codex_protocol::TranscriptFormat::Line; "legacy_conversation")]
-#[tokio::test]
-async fn load_config_uses_auto_review_guardian_policy_config(
-    features: &str,
-    expected_mode: codex_protocol::TranscriptFormat,
-) -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cfg = ConfigToml {
-        features: Some(toml::from_str(features).unwrap()),
-        auto_review: Some(AutoReviewToml {
-            policy: Some("  Use the user-configured guardian policy.  ".to_string()),
-            ..Default::default()
-        }),
-        ..Default::default()
-    };
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides {
-            cwd: Some(codex_home.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        (
-            config.guardian_transcript_mode,
-            config.guardian_policy_config.as_deref(),
-        ),
-        (
-            expected_mode,
-            Some("Use the user-configured guardian policy."),
-        )
-    );
-
-    assert_eq!(
-        config.startup_warnings.iter().any(|warning| warning
-            .contains("`[features.guardianv2].async_classifier_mode` is deprecated and ignored.")),
-        features.contains("async_classifier_mode"),
-    );
-
-    Ok(())
-}
-
-#[test_case::test_case("sync")]
-#[test_case::test_case("async")]
-#[tokio::test]
-async fn elastic_budget_is_opt_in_and_validated(target: &str) {
-    let excessive_minimum = codex_guardian_context::DEFAULT_MAX_INPUT_TOKENS + 1;
-    let minimum_mismatch = format!(
-        r#"[features.guardianv2.sync_elastic_sections.root_conversation_messages]
-min_total_section_tokens = {excessive_minimum}
-max_section_entry_tokens = 1
-"#
-    );
-    let maximum_below_minimum = r#"[features.guardianv2.sync_elastic_sections.root_conversation_messages]
-min_total_section_tokens = 1
-max_section_entry_tokens = 1
-max_total_section_tokens = 0
-"#;
-    let home = TempDir::new().unwrap();
-    for sections in [
-        r#"[features.guardianv2.sync_elastic_sections.transcript_tools]
-min_total_section_tokens = 1
-max_section_entry_tokens = 0
-"#,
-        "",
-        maximum_below_minimum,
-        minimum_mismatch.as_str(),
-        r#"[features.guardianv2.sync_elastic_sections.root_messages]
-min_total_section_tokens = 1
-max_section_entry_tokens = 1
-[features.guardianv2.sync_elastic_sections.root_conversation_messages]
-min_total_section_tokens = 1
-max_section_entry_tokens = 1
-"#,
-    ] {
-        let sections = sections.replace("sync_", &format!("{target}_"));
-        for enabled in [false, true] {
-            let result = Config::load_from_base_config_with_overrides(
-                toml::from_str(&format!(
-                    "[features.guardianv2]\nenabled = false\n{target}_elastic_budgeting = {enabled}\n{sections}"
-                ))
-                .unwrap(),
-                ConfigOverrides {
-                    cwd: Some(home.path().to_path_buf()),
-                    ..Default::default()
-                },
-                home.abs(),
-            )
-            .await;
-            assert_eq!(result.is_err(), enabled);
-        }
-    }
-}
-
-#[tokio::test]
-async fn transcript_audio_elastic_budget_loads_for_both_reviewers() {
-    use codex_guardian_context::ElasticSection;
-    use codex_guardian_context::ElasticSectionLimits;
-
-    const AUDIO_RESERVATION_TOKENS: usize = 2_000;
-    const AUDIO_ENTRY_TOKENS: usize = 500;
-    const AUDIO_MAXIMUM_TOKENS: usize = 4_000;
-    let mut policy = core_test_support::guardian::elastic_budget_config();
-    let messages = policy.sections[&ElasticSection::TranscriptMessages];
-    policy.sections.insert(
-        ElasticSection::TranscriptMessages,
-        ElasticSectionLimits::new(
-            messages.min_total_section_tokens() - AUDIO_RESERVATION_TOKENS,
-            messages.max_section_entry_tokens(),
-        )
-        .unwrap(),
-    );
-    policy.sections.insert(
-        ElasticSection::TranscriptAudio,
-        ElasticSectionLimits::new(AUDIO_RESERVATION_TOKENS, AUDIO_ENTRY_TOKENS)
-            .unwrap()
-            .with_max_total_section_tokens(AUDIO_MAXIMUM_TOKENS)
-            .unwrap(),
-    );
-    let sections = toml::Value::try_from(&policy.sections).unwrap();
-    let home = TempDir::new().unwrap();
-    let config = Config::load_from_base_config_with_overrides(
-        toml::from_str(&format!(
-            "[features.guardianv2]\nsync_elastic_budgeting = true\nasync_elastic_budgeting = true\nsync_elastic_sections = {sections}\nasync_elastic_sections = {sections}"
-        ))
-        .unwrap(),
-        ConfigOverrides {
-            cwd: Some(home.path().to_path_buf()),
-            ..Default::default()
-        },
-        home.abs(),
-    )
-    .await
-    .unwrap();
-    assert_eq!(
-        (
-            config.guardian_sync_elastic_budget,
-            config.guardian_async_elastic_budget
-        ),
-        (Some(policy.clone()), Some(policy)),
-    );
-}
-
-#[tokio::test]
-async fn async_elastic_opt_in_preserves_fixed_capture() {
-    let mut config = super::test_config().await;
-    config.guardian_async_elastic_budget =
-        Some(core_test_support::guardian::elastic_budget_config());
-    assert_eq!(
-        config.guardian_context_budgeting(),
-        codex_guardian_context::ContextBudgeting::Fixed,
-    );
-}
-
-#[tokio::test]
-async fn requirements_guardian_policy_beats_auto_review() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    for (managed_extra, expected_extra) in [
-        (
-            Some("  Use the managed additional policy.  "),
-            Some("Use the managed additional policy."),
-        ),
-        (Some("   "), None),
-        (None, None),
-    ] {
-        let config_layer_stack = ConfigLayerStack::new(
-            Vec::new(),
-            Default::default(),
-            codex_config::ConfigRequirementsToml {
-                guardian_policy_config: Some("Use the managed guardian policy.".to_string()),
-                guardian_extra_policy: managed_extra.map(str::to_owned),
-                ..Default::default()
-            },
-        )
-        .map_err(std::io::Error::other)?;
-        let cfg = ConfigToml {
-            auto_review: Some(AutoReviewToml {
-                policy: Some("Use the user-configured guardian policy.".to_string()),
-                ..Default::default()
-            }),
-            ..Default::default()
-        };
-
-        let config = Config::load_config_with_layer_stack(
-            LOCAL_FS.as_ref(),
-            cfg,
-            ConfigOverrides {
-                cwd: Some(codex_home.path().to_path_buf()),
-                ..Default::default()
-            },
-            codex_home.abs(),
-            config_layer_stack,
-        )
-        .await?;
-
-        assert_eq!(
-            (
-                config.guardian_policy_config.as_deref(),
-                config.guardian_extra_policy.as_deref(),
-            ),
-            (Some("Use the managed guardian policy."), expected_extra,)
-        );
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_ignores_empty_auto_review_guardian_policy_config() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cfg = ConfigToml {
-        auto_review: Some(AutoReviewToml {
-            policy: Some("   ".to_string()),
-            experimental_conversation_history_prompt: Some(String::new()),
-            ..Default::default()
-        }),
-        ..Default::default()
-    };
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides {
-            cwd: Some(codex_home.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        (
-            config.guardian_policy_config,
-            config.guardian_extra_policy,
-            config.guardian_conversation_history_prompt,
-        ),
-        (None, None, None)
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_ignores_empty_requirements_guardian_policy_config() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let config_layer_stack = ConfigLayerStack::new(
-        Vec::new(),
-        Default::default(),
-        codex_config::ConfigRequirementsToml {
-            guardian_policy_config: Some("   ".to_string()),
-            guardian_extra_policy: Some("   ".to_string()),
-            ..Default::default()
-        },
-    )
-    .map_err(std::io::Error::other)?;
-
-    let config = Config::load_config_with_layer_stack(
-        LOCAL_FS.as_ref(),
-        ConfigToml::default(),
-        ConfigOverrides {
-            cwd: Some(codex_home.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-        config_layer_stack,
-    )
-    .await?;
-
-    assert_eq!(
-        (config.guardian_policy_config, config.guardian_extra_policy),
-        (None, None)
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_rejects_missing_agent_role_config_file() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let missing_path = codex_home.path().join("agents").join("researcher.toml");
-    let cfg = ConfigToml {
-        agents: Some(AgentsToml {
-            enabled: None,
-            max_concurrent_threads_per_session: None,
-            max_depth: None,
-            default_subagent_model: None,
-            default_subagent_reasoning_effort: None,
-            job_max_runtime_seconds: None,
-            interrupt_message: None,
-            roles: BTreeMap::from([(
-                "researcher".to_string(),
-                AgentRoleToml {
-                    description: Some("Research role".to_string()),
-                    config_file: Some(missing_path.abs()),
-                    nickname_candidates: None,
-                },
-            )]),
-        }),
-        ..Default::default()
-    };
-
-    let result = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await;
-    let err = result.expect_err("missing role config file should be rejected");
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    let message = err.to_string();
-    assert!(message.contains("agents.researcher.config_file"));
-    assert!(message.contains("must point to an existing file"));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn agent_role_relative_config_file_resolves_against_config_toml() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let role_config_path = codex_home.path().join("agents").join("researcher.toml");
-    tokio::fs::create_dir_all(
-        role_config_path
-            .parent()
-            .expect("role config should have a parent directory"),
-    )
-    .await?;
-    tokio::fs::write(
-        &role_config_path,
-        "developer_instructions = \"Research carefully\"\nmodel = \"gpt-5\"",
-    )
-    .await?;
-    tokio::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[agents.researcher]
-description = "Research role"
-config_file = "./agents/researcher.toml"
-nickname_candidates = ["Hypatia", "Noether"]
-"#,
-    )
-    .await?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-    assert_eq!(
-        config
-            .agent_roles
-            .get("researcher")
-            .and_then(|role| role.config_file.as_ref()),
-        Some(&role_config_path)
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("researcher")
-            .and_then(|role| role.nickname_candidates.as_ref())
-            .map(|candidates| candidates.iter().map(String::as_str).collect::<Vec<_>>()),
-        Some(vec!["Hypatia", "Noether"])
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn agent_role_relative_config_file_resolves_from_config_layer() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let role_config_path = codex_home.path().join("agents").join("researcher.toml");
-    tokio::fs::create_dir_all(
-        role_config_path
-            .parent()
-            .expect("role config should have a parent directory"),
-    )
-    .await?;
-    tokio::fs::write(
-        &role_config_path,
-        "developer_instructions = \"Research carefully\"\nmodel = \"gpt-5\"",
-    )
-    .await?;
-    let layer_config = toml::from_str(
-        r#"[agents.researcher]
-description = "Research role"
-config_file = "./agents/researcher.toml"
-"#,
-    )
-    .expect("agent role layer config should parse");
-    let config_layer_stack = codex_config::ConfigLayerStack::new(
-        vec![codex_config::ConfigLayerEntry::new(
-            ConfigLayerSource::User {
-                file: codex_home.path().join(CONFIG_TOML_FILE).abs(),
-                profile: None,
-            },
-            layer_config,
-        )],
-        Default::default(),
-        codex_config::ConfigRequirementsToml::default(),
-    )
-    .map_err(std::io::Error::other)?;
-
-    let config = Config::load_config_with_layer_stack(
-        LOCAL_FS.as_ref(),
-        ConfigToml::default(),
-        ConfigOverrides {
-            cwd: Some(codex_home.path().to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-        config_layer_stack,
-    )
-    .await?;
-
-    assert_eq!(
-        config
-            .agent_roles
-            .get("researcher")
-            .and_then(|role| role.config_file.as_ref()),
-        Some(&role_config_path)
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn agent_role_file_metadata_overrides_config_toml_metadata() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let role_config_path = codex_home.path().join("agents").join("researcher.toml");
-    tokio::fs::create_dir_all(
-        role_config_path
-            .parent()
-            .expect("role config should have a parent directory"),
-    )
-    .await?;
-    tokio::fs::write(
-        &role_config_path,
-        r#"
-description = "Role metadata from file"
-nickname_candidates = ["Hypatia"]
-developer_instructions = "Research carefully"
-model = "gpt-5.2"
-"#,
-    )
-    .await?;
-    tokio::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[agents.researcher]
-description = "Research role from config"
-config_file = "./agents/researcher.toml"
-nickname_candidates = ["Noether"]
-"#,
-    )
-    .await?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-    let role = config
-        .agent_roles
-        .get("researcher")
-        .expect("researcher role should load");
-    assert_eq!(role.description.as_deref(), Some("Role metadata from file"));
-    assert_eq!(role.config_file.as_ref(), Some(&role_config_path));
-    assert_eq!(
-        role.nickname_candidates
-            .as_ref()
-            .map(|candidates| candidates.iter().map(String::as_str).collect::<Vec<_>>()),
-        Some(vec!["Hypatia"])
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn agent_role_file_without_developer_instructions_is_dropped_with_warning()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let repo_root = TempDir::new()?;
-    let nested_cwd = repo_root.path().join("packages").join("app");
-    std::fs::create_dir_all(repo_root.path().join(".git"))?;
-    std::fs::write(repo_root.path().join(".git/HEAD"), "ref: refs/heads/main\n")?;
-    std::fs::create_dir_all(&nested_cwd)?;
-
-    let workspace_key = repo_root.path().to_string_lossy().replace('\\', "\\\\");
-    tokio::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        format!(
-            r#"[projects."{workspace_key}"]
-trust_level = "trusted"
-"#
-        ),
-    )
-    .await?;
-
-    let standalone_agents_dir = repo_root.path().join(".codex").join("agents");
-    tokio::fs::create_dir_all(&standalone_agents_dir).await?;
-    tokio::fs::write(
-        standalone_agents_dir.join("researcher.toml"),
-        r#"
-name = "researcher"
-description = "Role metadata from file"
-model = "gpt-5.2"
-"#,
-    )
-    .await?;
-    tokio::fs::write(
-        standalone_agents_dir.join("reviewer.toml"),
-        r#"
-name = "reviewer"
-description = "Review role"
-developer_instructions = "Review carefully"
-model = "gpt-5.2"
-"#,
-    )
-    .await?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .harness_overrides(ConfigOverrides {
-            cwd: Some(nested_cwd),
-            ..Default::default()
-        })
-        .build()
-        .await?;
-    assert!(!config.agent_roles.contains_key("researcher"));
-    assert_eq!(
-        config
-            .agent_roles
-            .get("reviewer")
-            .and_then(|role| role.description.as_deref()),
-        Some("Review role")
-    );
-    assert!(
-        config
-            .startup_warnings
-            .iter()
-            .any(|warning| warning.contains("must define `developer_instructions`"))
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn legacy_agent_role_config_file_allows_missing_developer_instructions() -> std::io::Result<()>
-{
-    let codex_home = TempDir::new()?;
-    let role_config_path = codex_home.path().join("agents").join("researcher.toml");
-    tokio::fs::create_dir_all(
-        role_config_path
-            .parent()
-            .expect("role config should have a parent directory"),
-    )
-    .await?;
-    tokio::fs::write(
-        &role_config_path,
-        r#"
-model = "gpt-5.2"
-model_reasoning_effort = "high"
-"#,
-    )
-    .await?;
-    tokio::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[agents.researcher]
-description = "Research role from config"
-config_file = "./agents/researcher.toml"
-"#,
-    )
-    .await?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-    assert_eq!(
-        config
-            .agent_roles
-            .get("researcher")
-            .and_then(|role| role.description.as_deref()),
-        Some("Research role from config")
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("researcher")
-            .and_then(|role| role.config_file.as_ref()),
-        Some(&role_config_path)
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn agent_role_without_description_after_merge_is_dropped_with_warning() -> std::io::Result<()>
-{
-    let codex_home = TempDir::new()?;
-    let role_config_path = codex_home.path().join("agents").join("researcher.toml");
-    tokio::fs::create_dir_all(
-        role_config_path
-            .parent()
-            .expect("role config should have a parent directory"),
-    )
-    .await?;
-    tokio::fs::write(
-        &role_config_path,
-        r#"
-developer_instructions = "Research carefully"
-model = "gpt-5.2"
-"#,
-    )
-    .await?;
-    tokio::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[agents.researcher]
-config_file = "./agents/researcher.toml"
-
-[agents.reviewer]
-description = "Review role"
-"#,
-    )
-    .await?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-    assert!(!config.agent_roles.contains_key("researcher"));
-    assert_eq!(
-        config
-            .agent_roles
-            .get("reviewer")
-            .and_then(|role| role.description.as_deref()),
-        Some("Review role")
-    );
-    assert!(
-        config
-            .startup_warnings
-            .iter()
-            .any(|warning| warning.contains("agent role `researcher` must define a description"))
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn discovered_agent_role_file_without_name_is_dropped_with_warning() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let repo_root = TempDir::new()?;
-    let nested_cwd = repo_root.path().join("packages").join("app");
-    std::fs::create_dir_all(repo_root.path().join(".git"))?;
-    std::fs::write(repo_root.path().join(".git/HEAD"), "ref: refs/heads/main\n")?;
-    std::fs::create_dir_all(&nested_cwd)?;
-
-    let workspace_key = repo_root.path().to_string_lossy().replace('\\', "\\\\");
-    tokio::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        format!(
-            r#"[projects."{workspace_key}"]
-trust_level = "trusted"
-"#
-        ),
-    )
-    .await?;
-
-    let standalone_agents_dir = repo_root.path().join(".codex").join("agents");
-    tokio::fs::create_dir_all(&standalone_agents_dir).await?;
-    tokio::fs::write(
-        standalone_agents_dir.join("researcher.toml"),
-        r#"
-description = "Role metadata from file"
-developer_instructions = "Research carefully"
-"#,
-    )
-    .await?;
-    tokio::fs::write(
-        standalone_agents_dir.join("reviewer.toml"),
-        r#"
-name = "reviewer"
-description = "Review role"
-developer_instructions = "Review carefully"
-"#,
-    )
-    .await?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .harness_overrides(ConfigOverrides {
-            cwd: Some(nested_cwd),
-            ..Default::default()
-        })
-        .build()
-        .await?;
-    assert!(!config.agent_roles.contains_key("researcher"));
-    assert_eq!(
-        config
-            .agent_roles
-            .get("reviewer")
-            .and_then(|role| role.description.as_deref()),
-        Some("Review role")
-    );
-    assert!(
-        config
-            .startup_warnings
-            .iter()
-            .any(|warning| warning.contains("must define a non-empty `name`"))
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn agent_role_file_name_takes_precedence_over_config_key() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let role_config_path = codex_home.path().join("agents").join("researcher.toml");
-    tokio::fs::create_dir_all(
-        role_config_path
-            .parent()
-            .expect("role config should have a parent directory"),
-    )
-    .await?;
-    tokio::fs::write(
-        &role_config_path,
-        r#"
-name = "archivist"
-description = "Role metadata from file"
-developer_instructions = "Research carefully"
-model = "gpt-5.2"
-"#,
-    )
-    .await?;
-    tokio::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[agents.researcher]
-description = "Research role from config"
-config_file = "./agents/researcher.toml"
-"#,
-    )
-    .await?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-    assert_eq!(config.agent_roles.contains_key("researcher"), false);
-    let role = config
-        .agent_roles
-        .get("archivist")
-        .expect("role should use file-provided name");
-    assert_eq!(role.description.as_deref(), Some("Role metadata from file"));
-    assert_eq!(role.config_file.as_ref(), Some(&role_config_path));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn loads_legacy_split_agent_roles_from_config_toml() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let researcher_path = codex_home.path().join("agents").join("researcher.toml");
-    let reviewer_path = codex_home.path().join("agents").join("reviewer.toml");
-    tokio::fs::create_dir_all(
-        researcher_path
-            .parent()
-            .expect("role config should have a parent directory"),
-    )
-    .await?;
-    tokio::fs::write(
-        &researcher_path,
-        "developer_instructions = \"Research carefully\"\nmodel = \"gpt-5\"",
-    )
-    .await?;
-    tokio::fs::write(
-        &reviewer_path,
-        "developer_instructions = \"Review carefully\"\nmodel = \"gpt-4.1\"",
-    )
-    .await?;
-    tokio::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[agents.researcher]
-description = "Research role"
-config_file = "./agents/researcher.toml"
-nickname_candidates = ["Hypatia", "Noether"]
-
-[agents.reviewer]
-description = "Review role"
-config_file = "./agents/reviewer.toml"
-nickname_candidates = ["Atlas"]
-"#,
-    )
-    .await?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-
-    assert_eq!(
-        config
-            .agent_roles
-            .get("researcher")
-            .and_then(|role| role.description.as_deref()),
-        Some("Research role")
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("researcher")
-            .and_then(|role| role.config_file.as_ref()),
-        Some(&researcher_path)
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("researcher")
-            .and_then(|role| role.nickname_candidates.as_ref())
-            .map(|candidates| candidates.iter().map(String::as_str).collect::<Vec<_>>()),
-        Some(vec!["Hypatia", "Noether"])
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("reviewer")
-            .and_then(|role| role.description.as_deref()),
-        Some("Review role")
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("reviewer")
-            .and_then(|role| role.config_file.as_ref()),
-        Some(&reviewer_path)
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("reviewer")
-            .and_then(|role| role.nickname_candidates.as_ref())
-            .map(|candidates| candidates.iter().map(String::as_str).collect::<Vec<_>>()),
-        Some(vec!["Atlas"])
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn discovers_multiple_standalone_agent_role_files() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let repo_root = TempDir::new()?;
-    let nested_cwd = repo_root.path().join("packages").join("app");
-    std::fs::create_dir_all(repo_root.path().join(".git"))?;
-    std::fs::write(repo_root.path().join(".git/HEAD"), "ref: refs/heads/main\n")?;
-    std::fs::create_dir_all(&nested_cwd)?;
-
-    let workspace_key = repo_root.path().to_string_lossy().replace('\\', "\\\\");
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        format!(
-            r#"[projects."{workspace_key}"]
-trust_level = "trusted"
-"#
-        ),
-    )?;
-
-    let root_agent = repo_root
-        .path()
-        .join(".codex")
-        .join("agents")
-        .join("root.toml");
-    std::fs::create_dir_all(
-        root_agent
-            .parent()
-            .expect("root agent should have a parent directory"),
-    )?;
-    std::fs::write(
-        &root_agent,
-        r#"
-name = "researcher"
-description = "from root"
-developer_instructions = "Research carefully"
-"#,
-    )?;
-
-    let nested_agent = repo_root
-        .path()
-        .join("packages")
-        .join(".codex")
-        .join("agents")
-        .join("review")
-        .join("nested.toml");
-    std::fs::create_dir_all(
-        nested_agent
-            .parent()
-            .expect("nested agent should have a parent directory"),
-    )?;
-    std::fs::write(
-        &nested_agent,
-        r#"
-name = "reviewer"
-description = "from nested"
-nickname_candidates = ["Atlas"]
-developer_instructions = "Review carefully"
-"#,
-    )?;
-
-    let sibling_agent = repo_root
-        .path()
-        .join("packages")
-        .join(".codex")
-        .join("agents")
-        .join("writer.toml");
-    std::fs::create_dir_all(
-        sibling_agent
-            .parent()
-            .expect("sibling agent should have a parent directory"),
-    )?;
-    std::fs::write(
-        &sibling_agent,
-        r#"
-name = "writer"
-description = "from sibling"
-nickname_candidates = ["Sagan"]
-developer_instructions = "Write carefully"
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .harness_overrides(ConfigOverrides {
-            cwd: Some(nested_cwd),
-            ..Default::default()
-        })
-        .build()
-        .await?;
-
-    assert_eq!(
-        config
-            .agent_roles
-            .get("researcher")
-            .and_then(|role| role.description.as_deref()),
-        Some("from root")
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("reviewer")
-            .and_then(|role| role.description.as_deref()),
-        Some("from nested")
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("reviewer")
-            .and_then(|role| role.nickname_candidates.as_ref())
-            .map(|candidates| candidates.iter().map(String::as_str).collect::<Vec<_>>()),
-        Some(vec!["Atlas"])
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("writer")
-            .and_then(|role| role.description.as_deref()),
-        Some("from sibling")
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("writer")
-            .and_then(|role| role.nickname_candidates.as_ref())
-            .map(|candidates| candidates.iter().map(String::as_str).collect::<Vec<_>>()),
-        Some(vec!["Sagan"])
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn mixed_legacy_and_standalone_agent_role_sources_merge_with_precedence()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let repo_root = TempDir::new()?;
-    let nested_cwd = repo_root.path().join("packages").join("app");
-    std::fs::create_dir_all(repo_root.path().join(".git"))?;
-    std::fs::write(repo_root.path().join(".git/HEAD"), "ref: refs/heads/main\n")?;
-    std::fs::create_dir_all(&nested_cwd)?;
-
-    let workspace_key = repo_root.path().to_string_lossy().replace('\\', "\\\\");
-    tokio::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        format!(
-            r#"[projects."{workspace_key}"]
-trust_level = "trusted"
-
-[agents.researcher]
-description = "Research role from config"
-config_file = "./agents/researcher.toml"
-nickname_candidates = ["Noether"]
-
-[agents.critic]
-description = "Critic role from config"
-config_file = "./agents/critic.toml"
-nickname_candidates = ["Ada"]
-"#
-        ),
-    )
-    .await?;
-
-    let home_agents_dir = codex_home.path().join("agents");
-    tokio::fs::create_dir_all(&home_agents_dir).await?;
-    tokio::fs::write(
-        home_agents_dir.join("researcher.toml"),
-        r#"
-developer_instructions = "Research carefully"
-model = "gpt-5.2"
-"#,
-    )
-    .await?;
-    tokio::fs::write(
-        home_agents_dir.join("critic.toml"),
-        r#"
-developer_instructions = "Critique carefully"
-model = "gpt-4.1"
-"#,
-    )
-    .await?;
-
-    let standalone_agents_dir = repo_root.path().join(".codex").join("agents");
-    tokio::fs::create_dir_all(&standalone_agents_dir).await?;
-    tokio::fs::write(
-        standalone_agents_dir.join("researcher.toml"),
-        r#"
-name = "researcher"
-description = "Research role from file"
-nickname_candidates = ["Hypatia"]
-developer_instructions = "Research from file"
-model = "gpt-5-mini"
-"#,
-    )
-    .await?;
-    tokio::fs::write(
-        standalone_agents_dir.join("writer.toml"),
-        r#"
-name = "writer"
-description = "Writer role from file"
-nickname_candidates = ["Sagan"]
-developer_instructions = "Write carefully"
-model = "gpt-5.2"
-"#,
-    )
-    .await?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .harness_overrides(ConfigOverrides {
-            cwd: Some(nested_cwd),
-            ..Default::default()
-        })
-        .build()
-        .await?;
-
-    assert_eq!(
-        config
-            .agent_roles
-            .get("researcher")
-            .and_then(|role| role.description.as_deref()),
-        Some("Research role from file")
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("researcher")
-            .and_then(|role| role.config_file.as_ref()),
-        Some(&standalone_agents_dir.join("researcher.toml"))
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("researcher")
-            .and_then(|role| role.nickname_candidates.as_ref())
-            .map(|candidates| candidates.iter().map(String::as_str).collect::<Vec<_>>()),
-        Some(vec!["Hypatia"])
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("critic")
-            .and_then(|role| role.description.as_deref()),
-        Some("Critic role from config")
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("critic")
-            .and_then(|role| role.config_file.as_ref()),
-        Some(&home_agents_dir.join("critic.toml"))
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("critic")
-            .and_then(|role| role.nickname_candidates.as_ref())
-            .map(|candidates| candidates.iter().map(String::as_str).collect::<Vec<_>>()),
-        Some(vec!["Ada"])
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("writer")
-            .and_then(|role| role.description.as_deref()),
-        Some("Writer role from file")
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("writer")
-            .and_then(|role| role.nickname_candidates.as_ref())
-            .map(|candidates| candidates.iter().map(String::as_str).collect::<Vec<_>>()),
-        Some(vec!["Sagan"])
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn higher_precedence_agent_role_can_inherit_description_from_lower_layer()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let repo_root = TempDir::new()?;
-    let nested_cwd = repo_root.path().join("packages").join("app");
-    std::fs::create_dir_all(repo_root.path().join(".git"))?;
-    std::fs::write(repo_root.path().join(".git/HEAD"), "ref: refs/heads/main\n")?;
-    std::fs::create_dir_all(&nested_cwd)?;
-
-    let workspace_key = repo_root.path().to_string_lossy().replace('\\', "\\\\");
-    tokio::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        format!(
-            r#"[projects."{workspace_key}"]
-trust_level = "trusted"
-
-[agents.researcher]
-description = "Research role from config"
-config_file = "./agents/researcher.toml"
-"#
-        ),
-    )
-    .await?;
-
-    let home_agents_dir = codex_home.path().join("agents");
-    tokio::fs::create_dir_all(&home_agents_dir).await?;
-    tokio::fs::write(
-        home_agents_dir.join("researcher.toml"),
-        r#"
-developer_instructions = "Research carefully"
-model = "gpt-5.2"
-"#,
-    )
-    .await?;
-
-    let standalone_agents_dir = repo_root.path().join(".codex").join("agents");
-    tokio::fs::create_dir_all(&standalone_agents_dir).await?;
-    tokio::fs::write(
-        standalone_agents_dir.join("researcher.toml"),
-        r#"
-name = "researcher"
-nickname_candidates = ["Hypatia"]
-developer_instructions = "Research from file"
-model = "gpt-5-mini"
-"#,
-    )
-    .await?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .harness_overrides(ConfigOverrides {
-            cwd: Some(nested_cwd),
-            ..Default::default()
-        })
-        .build()
-        .await?;
-
-    assert_eq!(
-        config
-            .agent_roles
-            .get("researcher")
-            .and_then(|role| role.description.as_deref()),
-        Some("Research role from config")
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("researcher")
-            .and_then(|role| role.config_file.as_ref()),
-        Some(&standalone_agents_dir.join("researcher.toml"))
-    );
-    assert_eq!(
-        config
-            .agent_roles
-            .get("researcher")
-            .and_then(|role| role.nickname_candidates.as_ref())
-            .map(|candidates| candidates.iter().map(String::as_str).collect::<Vec<_>>()),
-        Some(vec!["Hypatia"])
-    );
-
-    Ok(())
-}
-
-#[test]
-fn legacy_agent_job_max_runtime_seconds_is_accepted_as_noop() {
-    let parsed = toml::from_str::<ConfigToml>(
-        r#"
-[agents]
-job_max_runtime_seconds = 900
-"#,
-    )
-    .expect("legacy agent job setting should deserialize");
-
-    assert_eq!(
-        parsed.agents,
-        Some(AgentsToml {
-            job_max_runtime_seconds: Some(900),
-            ..Default::default()
-        })
-    );
-}
-
-#[tokio::test]
-async fn legacy_multi_agent_opt_out_survives_a_session_override() -> std::io::Result<()> {
-    let home = TempDir::new()?;
-    std::fs::write(
-        home.path().join(CONFIG_TOML_FILE),
-        "[features]\nmulti_agent = false\n",
-    )?;
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(home.path().to_path_buf())
-        .fallback_cwd(Some(home.path().to_path_buf()))
-        .cli_overrides(vec![("features.multi_agent".to_string(), true.into())])
-        .build()
-        .await?;
-    assert!(config.features.enabled(Feature::Collab));
-    assert_eq!(
-        legacy_multi_agent_disabled_sources(&config.config_layer_stack),
-        ["user"]
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_resolves_agent_controls() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cfg = ConfigToml {
-        agents: Some(AgentsToml {
-            enabled: Some(false),
-            max_depth: Some(2),
-            default_subagent_model: Some("gpt-5.6-terra".to_string()),
-            default_subagent_reasoning_effort: Some(ReasoningEffort::High),
-            interrupt_message: Some(false),
-            ..Default::default()
-        }),
-        ..Default::default()
-    };
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        (
-            config.agents_enabled,
-            config.agent_max_depth,
-            config.agent_default_subagent_model.as_deref(),
-            config.agent_default_subagent_reasoning_effort,
-            config.agent_interrupt_message_enabled,
-        ),
-        (
-            false,
-            2,
-            Some("gpt-5.6-terra"),
-            Some(ReasoningEffort::High),
-            false,
-        )
-    );
-
-    Ok(())
-}
-
-#[test]
-fn agents_max_threads_alias_matches_canonical_config() {
-    let canonical: ConfigToml = toml::from_str(
-        r#"[agents]
-max_concurrent_threads_per_session = 7
-"#,
-    )
-    .expect("canonical agents thread limit should parse");
-    let legacy: ConfigToml = toml::from_str(
-        r#"[agents]
-max_threads = 7
-"#,
-    )
-    .expect("legacy agents thread limit should parse");
-
-    assert_eq!(legacy, canonical);
-    let serialized = toml::to_string(&legacy).expect("agents config should serialize");
-    assert!(serialized.contains("max_concurrent_threads_per_session = 7"));
-    assert!(!serialized.contains("max_threads"));
-}
-
-#[tokio::test]
-async fn load_config_normalizes_agent_role_nickname_candidates() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cfg = ConfigToml {
-        agents: Some(AgentsToml {
-            enabled: None,
-            max_concurrent_threads_per_session: None,
-            max_depth: None,
-            default_subagent_model: None,
-            default_subagent_reasoning_effort: None,
-            job_max_runtime_seconds: None,
-            interrupt_message: None,
-            roles: BTreeMap::from([(
-                "researcher".to_string(),
-                AgentRoleToml {
-                    description: Some("Research role".to_string()),
-                    config_file: None,
-                    nickname_candidates: Some(vec![
-                        "  Hypatia  ".to_string(),
-                        "Noether".to_string(),
-                    ]),
-                },
-            )]),
-        }),
-        ..Default::default()
-    };
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config
-            .agent_roles
-            .get("researcher")
-            .and_then(|role| role.nickname_candidates.as_ref())
-            .map(|candidates| candidates.iter().map(String::as_str).collect::<Vec<_>>()),
-        Some(vec!["Hypatia", "Noether"])
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_rejects_empty_agent_role_nickname_candidates() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cfg = ConfigToml {
-        agents: Some(AgentsToml {
-            enabled: None,
-            max_concurrent_threads_per_session: None,
-            max_depth: None,
-            default_subagent_model: None,
-            default_subagent_reasoning_effort: None,
-            job_max_runtime_seconds: None,
-            interrupt_message: None,
-            roles: BTreeMap::from([(
-                "researcher".to_string(),
-                AgentRoleToml {
-                    description: Some("Research role".to_string()),
-                    config_file: None,
-                    nickname_candidates: Some(Vec::new()),
-                },
-            )]),
-        }),
-        ..Default::default()
-    };
-
-    let result = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await;
-    let err = result.expect_err("empty nickname candidates should be rejected");
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert!(
-        err.to_string()
-            .contains("agents.researcher.nickname_candidates")
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_rejects_duplicate_agent_role_nickname_candidates() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cfg = ConfigToml {
-        agents: Some(AgentsToml {
-            enabled: None,
-            max_concurrent_threads_per_session: None,
-            max_depth: None,
-            default_subagent_model: None,
-            default_subagent_reasoning_effort: None,
-            job_max_runtime_seconds: None,
-            interrupt_message: None,
-            roles: BTreeMap::from([(
-                "researcher".to_string(),
-                AgentRoleToml {
-                    description: Some("Research role".to_string()),
-                    config_file: None,
-                    nickname_candidates: Some(vec!["Hypatia".to_string(), " Hypatia ".to_string()]),
-                },
-            )]),
-        }),
-        ..Default::default()
-    };
-
-    let result = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await;
-    let err = result.expect_err("duplicate nickname candidates should be rejected");
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert!(
-        err.to_string()
-            .contains("agents.researcher.nickname_candidates cannot contain duplicates")
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_rejects_unsafe_agent_role_nickname_candidates() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cfg = ConfigToml {
-        agents: Some(AgentsToml {
-            enabled: None,
-            max_concurrent_threads_per_session: None,
-            max_depth: None,
-            default_subagent_model: None,
-            default_subagent_reasoning_effort: None,
-            job_max_runtime_seconds: None,
-            interrupt_message: None,
-            roles: BTreeMap::from([(
-                "researcher".to_string(),
-                AgentRoleToml {
-                    description: Some("Research role".to_string()),
-                    config_file: None,
-                    nickname_candidates: Some(vec!["Agent <One>".to_string()]),
-                },
-            )]),
-        }),
-        ..Default::default()
-    };
-
-    let result = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await;
-    let err = result.expect_err("unsafe nickname candidates should be rejected");
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert!(err.to_string().contains(
-            "agents.researcher.nickname_candidates may only contain ASCII letters, digits, spaces, hyphens, and underscores"
-        ));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn model_catalog_json_loads_from_path() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let catalog_path = codex_home.path().join("catalog.json");
-    let mut catalog = bundled_models_response()
-        .unwrap_or_else(|err| panic!("bundled models.json should parse: {err}"));
-    catalog.models = catalog.models.into_iter().take(1).collect();
-    std::fs::write(
-        &catalog_path,
-        serde_json::to_string(&catalog).expect("serialize catalog"),
-    )?;
-
-    let cfg = ConfigToml {
-        model_catalog_json: Some(catalog_path.abs()),
-        ..Default::default()
-    };
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(config.model_catalog, Some(catalog));
-    Ok(())
-}
-
-#[tokio::test]
-async fn model_catalog_json_rejects_empty_catalog() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let catalog_path = codex_home.path().join("catalog.json");
-    std::fs::write(&catalog_path, r#"{"models":[]}"#)?;
-
-    let cfg = ConfigToml {
-        model_catalog_json: Some(catalog_path.abs()),
-        ..Default::default()
-    };
-
-    let err = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await
-    .expect_err("empty custom catalog should fail config load");
-
-    assert_eq!(err.kind(), ErrorKind::InvalidData);
-    assert!(
-        err.to_string().contains("must contain at least one model"),
-        "unexpected error: {err}"
-    );
-    Ok(())
-}
-
-fn create_test_fixture() -> std::io::Result<PrecedenceTestFixture> {
-    let toml = r#"
-model = "o3"
-approval_policy = "on-request"
-
-[analytics]
-enabled = true
-
-[model_providers.openai-custom]
-name = "OpenAI custom"
-base_url = "https://api.openai.com/v1"
-env_key = "OPENAI_API_KEY"
-wire_api = "responses"
-request_max_retries = 4            # retry failed HTTP requests
-stream_max_retries = 10            # retry dropped SSE streams
-stream_idle_timeout_ms = 300000    # 5m idle timeout
-websocket_connect_timeout_ms = 15000
-
-[profiles.o3]
-model = "o3"
-model_provider = "openai"
-approval_policy = "never"
-model_reasoning_effort = "high"
-model_reasoning_summary = "detailed"
-
-[profiles.gpt3]
-model = "gpt-3.5-turbo"
-model_provider = "openai-custom"
-
-[profiles.zdr]
-model = "o3"
-model_provider = "openai"
-approval_policy = "on-request"
-
-[profiles.zdr.analytics]
-enabled = false
-
-[profiles.gpt5]
-model = "gpt-5.4"
-model_provider = "openai"
-approval_policy = "on-request"
-model_reasoning_effort = "high"
-model_reasoning_summary = "detailed"
-model_verbosity = "high"
-"#;
-
-    let cfg: ConfigToml = toml::from_str(toml).expect("TOML deserialization should succeed");
-
-    // Use a temporary directory for the cwd so it does not contain an
-    // AGENTS.md file.
-    let cwd_temp_dir = TempDir::new().unwrap();
-    let cwd = cwd_temp_dir.path().to_path_buf();
-    // Make it look like a Git repo so it does not search for AGENTS.md in
-    // a parent folder, either.
-    std::fs::write(cwd.join(".git"), "gitdir: nowhere")?;
-
-    let codex_home_temp_dir = TempDir::new().unwrap();
-
-    Ok(PrecedenceTestFixture {
-        cwd: cwd_temp_dir,
-        codex_home: codex_home_temp_dir,
-        cfg,
-    })
-}
-
-#[tokio::test]
-async fn legacy_profile_selection_is_rejected() -> std::io::Result<()> {
-    let mut fixture = create_test_fixture()?;
-    fixture.cfg.profile = Some("gpt3".to_string());
-
-    let err = Config::load_from_base_config_with_overrides(
-        fixture.cfg.clone(),
-        ConfigOverrides {
-            cwd: Some(fixture.cwd_path()),
-            ..Default::default()
-        },
-        fixture.codex_home(),
-    )
-    .await
-    .expect_err("legacy profile selection should be rejected");
-
-    assert_eq!(err.kind(), ErrorKind::InvalidData);
-    assert!(
-        err.to_string()
-            .contains("legacy `profile = \"gpt3\"` config is no longer supported"),
-        "unexpected error: {err}"
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn metrics_exporter_defaults_to_statsig_when_missing() -> std::io::Result<()> {
-    let fixture = create_test_fixture()?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        fixture.cfg.clone(),
-        ConfigOverrides {
-            cwd: Some(fixture.cwd_path()),
-            ..Default::default()
-        },
-        fixture.codex_home(),
-    )
-    .await?;
-
-    assert_eq!(config.otel.metrics_exporter, OtelExporterKind::Statsig);
-    assert!(config.otel.log_sse_deltas);
-    assert!(!config.otel.agent_response_logging_enabled());
-    assert!(!config.otel.guardian_assessment_logging_enabled());
-    Ok(())
-}
-
-#[tokio::test]
-async fn trace_exporter_defaults_to_none_when_log_exporter_is_set() -> std::io::Result<()> {
-    let fixture = create_test_fixture()?;
-    let mut cfg = fixture.cfg.clone();
-    cfg.otel = Some(OtelConfigToml {
-        tool_result: Some(toml::from_str("max_bytes = 8192").expect("tool-result logging config")),
-        log_sse_deltas: Some(false),
-        log_agent_responses: Some(true),
-        log_guardian_assessments: Some(true),
-        exporter: Some(OtelExporterKind::OtlpHttp {
-            endpoint: "http://localhost:14318/v1/logs".to_string(),
-            headers: HashMap::new(),
-            protocol: codex_config::types::OtelHttpProtocol::Binary,
-            tls: None,
-        }),
-        metrics_exporter: Some(OtelExporterKind::None),
-        ..Default::default()
-    });
-
-    let mut config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides {
-            cwd: Some(fixture.cwd_path()),
-            ..Default::default()
-        },
-        fixture.codex_home(),
-    )
-    .await?;
-
-    assert_eq!(config.otel.tool_result.max_bytes, 8192);
-    assert!(!config.otel.log_sse_deltas);
-    assert!(config.otel.agent_response_logging_enabled());
-    assert!(config.otel.guardian_assessment_logging_enabled());
-    assert!(matches!(
-        config.otel.exporter,
-        OtelExporterKind::OtlpHttp { .. }
-    ));
-    assert_eq!(config.otel.trace_exporter, OtelExporterKind::None);
-    config.otel.exporter = OtelExporterKind::None;
-    assert!(!config.otel.guardian_assessment_logging_enabled());
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_applies_otel_trace_metadata() -> std::io::Result<()> {
-    let mut fixture = create_test_fixture()?;
-    fixture.cfg = toml::from_str(
-        r#"
-[otel]
-headers_helper = "company-auth telemetry-headers"
-headers_helper_refresh_interval_ms = 900000
-
-[otel.span_attributes]
-"example.trace_attr" = "enabled"
-
-[otel.tracestate.example]
-alpha = "one"
-beta = "two"
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-
-    let config = Config::load_from_base_config_with_overrides(
-        fixture.cfg.clone(),
-        ConfigOverrides {
-            cwd: Some(fixture.cwd_path()),
-            ..Default::default()
-        },
-        fixture.codex_home(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.otel.headers_helper.as_deref(),
-        Some("company-auth telemetry-headers")
-    );
-    assert_eq!(
-        config
-            .otel
-            .headers_helper_refresh_interval_ms
-            .unwrap()
-            .get(),
-        900000
-    );
-    assert_eq!(
-        config.otel.span_attributes,
-        HashMap::from([("example.trace_attr".to_string(), "enabled".to_string())])
-    );
-    assert_eq!(
-        config.otel.tracestate,
-        BTreeMap::from([(
-            "example".to_string(),
-            BTreeMap::from([
-                ("alpha".to_string(), "one".to_string()),
-                ("beta".to_string(), "two".to_string()),
-            ]),
-        )])
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn load_config_drops_invalid_otel_trace_metadata_entries() -> std::io::Result<()> {
-    let mut fixture = create_test_fixture()?;
-    fixture.cfg = toml::from_str(
-        r#"
-[otel]
-environment = "test"
-
-[otel.span_attributes]
-"" = "missing-key"
-"example.trace_attr" = "enabled"
-
-[otel.tracestate.example]
-alpha = "one"
-beta = "two\ntoo"
-
-[otel.tracestate.bad]
-alpha = "one\ntwo"
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-
-    let config = Config::load_from_base_config_with_overrides(
-        fixture.cfg.clone(),
-        ConfigOverrides {
-            cwd: Some(fixture.cwd_path()),
-            ..Default::default()
-        },
-        fixture.codex_home(),
-    )
-    .await?;
-
-    assert_eq!(config.otel.environment, "test");
-    assert_eq!(
-        config.otel.span_attributes,
-        HashMap::from([("example.trace_attr".to_string(), "enabled".to_string())])
-    );
-    assert_eq!(
-        config.otel.tracestate,
-        BTreeMap::from([(
-            "example".to_string(),
-            BTreeMap::from([("alpha".to_string(), "one".to_string())]),
-        )])
-    );
-    assert!(
-        config.startup_warnings.iter().any(|warning| {
-            warning.contains("Ignoring invalid `otel.span_attributes` config")
-                && warning.contains("configured span attribute key must not be empty")
-        }),
-        "{:?}",
-        config.startup_warnings
-    );
-    assert!(
-        config.startup_warnings.iter().any(|warning| {
-            warning.contains("Ignoring invalid `otel.tracestate` config")
-                && warning.contains("invalid configured tracestate value for example.beta")
-        }),
-        "{:?}",
-        config.startup_warnings
-    );
-    assert!(
-        config.startup_warnings.iter().any(|warning| {
-            warning.contains("Ignoring invalid `otel.tracestate` config")
-                && warning.contains("invalid configured tracestate value for bad.alpha")
-        }),
-        "{:?}",
-        config.startup_warnings
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn explicit_null_service_tier_override_maps_to_default_service_tier() -> std::io::Result<()> {
-    let fixture = create_test_fixture()?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        fixture.cfg.clone(),
-        ConfigOverrides {
-            cwd: Some(fixture.cwd_path()),
-            service_tier: Some(None),
-            ..Default::default()
-        },
-        fixture.codex_home(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.service_tier,
-        Some(SERVICE_TIER_DEFAULT_REQUEST_VALUE.to_string())
-    );
-    assert_eq!(config.notices.fast_default_opt_out, None);
-    Ok(())
-}
-
-#[tokio::test]
-async fn default_service_tier_override_uses_default_request_value() -> std::io::Result<()> {
-    let fixture = create_test_fixture()?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        fixture.cfg.clone(),
-        ConfigOverrides {
-            cwd: Some(fixture.cwd_path()),
-            service_tier: Some(Some("default".to_string())),
-            ..Default::default()
-        },
-        fixture.codex_home(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.service_tier,
-        Some(SERVICE_TIER_DEFAULT_REQUEST_VALUE.to_string())
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn legacy_fast_service_tier_override_uses_priority_request_value() -> std::io::Result<()> {
-    let fixture = create_test_fixture()?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        fixture.cfg.clone(),
-        ConfigOverrides {
-            cwd: Some(fixture.cwd_path()),
-            service_tier: Some(Some("fast".to_string())),
-            ..Default::default()
-        },
-        fixture.codex_home(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.service_tier,
-        Some(ServiceTier::Fast.request_value().to_string())
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn config_toml_priority_service_tier_uses_priority_request_value() -> std::io::Result<()> {
-    let mut fixture = create_test_fixture()?;
-    fixture.cfg.service_tier = Some(ServiceTier::Fast.request_value().to_string());
-    let cwd = fixture.cwd_path();
-    let codex_home = fixture.codex_home();
-
-    let config = Config::load_from_base_config_with_overrides(
-        fixture.cfg,
-        ConfigOverrides {
-            cwd: Some(cwd),
-            ..Default::default()
-        },
-        codex_home,
-    )
-    .await?;
-
-    assert_eq!(
-        config.service_tier,
-        Some(ServiceTier::Fast.request_value().to_string())
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn config_toml_service_tier_accepts_arbitrary_string() -> std::io::Result<()> {
-    let mut fixture = create_test_fixture()?;
-    fixture.cfg.service_tier = Some("experimental-tier-id".to_string());
-    let cwd = fixture.cwd_path();
-    let codex_home = fixture.codex_home();
-
-    let config = Config::load_from_base_config_with_overrides(
-        fixture.cfg,
-        ConfigOverrides {
-            cwd: Some(cwd),
-            ..Default::default()
-        },
-        codex_home,
-    )
-    .await?;
-
-    assert_eq!(
-        config.service_tier,
-        Some("experimental-tier-id".to_string())
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn config_toml_legacy_fast_service_tier_uses_priority_request_value() -> std::io::Result<()> {
-    let mut fixture = create_test_fixture()?;
-    fixture.cfg.service_tier = Some("fast".to_string());
-    let cwd = fixture.cwd_path();
-    let codex_home = fixture.codex_home();
-
-    let config = Config::load_from_base_config_with_overrides(
-        fixture.cfg,
-        ConfigOverrides {
-            cwd: Some(cwd),
-            ..Default::default()
-        },
-        codex_home,
-    )
-    .await?;
-
-    assert_eq!(
-        config.service_tier,
-        Some(ServiceTier::Fast.request_value().to_string())
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn fast_default_opt_out_notice_config_is_respected() -> std::io::Result<()> {
-    let fixture = create_test_fixture()?;
-    let mut cfg = fixture.cfg.clone();
-    cfg.notice = Some(Notice {
-        fast_default_opt_out: Some(true),
-        ..Default::default()
-    });
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides {
-            cwd: Some(fixture.cwd_path()),
-            ..Default::default()
-        },
-        fixture.codex_home(),
-    )
-    .await?;
-
-    assert_eq!(config.service_tier, None);
-    assert_eq!(config.notices.fast_default_opt_out, Some(true));
-    Ok(())
-}
-
-#[tokio::test]
-async fn test_requirements_web_search_mode_allowlist_does_not_warn_when_unset() -> anyhow::Result<()>
-{
-    let fixture = create_test_fixture()?;
-
-    let requirements_toml = codex_config::ConfigRequirementsToml {
-        gateway: None,
-        config_server: None,
-        model_provider: None,
-        model_providers: None,
-        allowed_login_methods: None,
-        allowed_chatgpt_workspaces: None,
-        cli_auth_credentials_store: None,
-        chatgpt_base_url: None,
-        sqlite_home: None,
-        unsafe_enforce_sqlite_journal_mode: None,
-        log_dir: None,
-        model_catalog_json: None,
-        check_for_update_on_startup: None,
-        allow_login_shell: None,
-        feedback: None,
-        allowed_approval_policies: None,
-        allowed_approvals_reviewers: None,
-        allowed_sandbox_modes: None,
-        allowed_permission_profiles: None,
-        default_permissions: None,
-        remote_sandbox_config: None,
-        allowed_web_search_modes: Some(vec![codex_config::WebSearchModeRequirement::Cached]),
-        application: None,
-        allow_managed_hooks_only: None,
-        allow_appshots: None,
-        allow_remote_control: None,
-        allow_browser_and_computer_use: None,
-        computer_use: None,
-        browser_use: None,
-        in_app_browser: None,
-        windows: None,
-        feature_requirements: None,
-        hooks: None,
-        mcp_servers: None,
-        plugins: None,
-        marketplaces: None,
-        otel: None,
-        apps: None,
-        rules: None,
-        enforce_residency: None,
-        network: None,
-        permissions: None,
-        auto_review: None,
-        models: None,
-        additional_developer_instructions: None,
-        guardian_policy_config: None,
-        guardian_extra_policy: None,
-    };
-    let requirement_source = codex_config::RequirementSource::Unknown;
-    let requirement_source_for_error = requirement_source.clone();
-    let allowed = vec![WebSearchMode::Disabled, WebSearchMode::Cached];
-    let constrained = Constrained::new(WebSearchMode::Cached, move |candidate| {
-        if matches!(candidate, WebSearchMode::Cached | WebSearchMode::Disabled) {
-            Ok(())
-        } else {
-            Err(ConstraintError::InvalidValue {
-                field_name: "web_search_mode",
-                candidate: format!("{candidate:?}"),
-                allowed: format!("{allowed:?}"),
-                requirement_source: requirement_source_for_error.clone(),
-            })
-        }
-    })?;
-    let requirements = codex_config::ConfigRequirements {
-        web_search_mode: codex_config::ConstrainedWithSource::new(
-            constrained,
-            Some(requirement_source),
-        ),
-        ..Default::default()
-    };
-    let config_layer_stack =
-        codex_config::ConfigLayerStack::new(Vec::new(), requirements, requirements_toml)
-            .expect("config layer stack");
-
-    let config = Config::load_config_with_layer_stack(
-        LOCAL_FS.as_ref(),
-        fixture.cfg.clone(),
-        ConfigOverrides {
-            cwd: Some(fixture.cwd_path()),
-            ..Default::default()
-        },
-        fixture.codex_home(),
-        config_layer_stack,
-    )
-    .await?;
-
-    assert!(
-        !config
-            .startup_warnings
-            .iter()
-            .any(|warning| warning.contains("Configured value for `web_search_mode`")),
-        "{:?}",
-        config.startup_warnings
-    );
-
-    Ok(())
-}
-
-#[test]
-fn test_set_project_trusted_writes_explicit_tables() -> anyhow::Result<()> {
-    let project_dir = Path::new("/some/path");
-    let mut doc = DocumentMut::new();
-
-    set_project_trust_level_inner(&mut doc, project_dir, TrustLevel::Trusted)?;
-
-    let contents = doc.to_string();
-
-    let raw_path = project_dir.to_string_lossy();
-    let path_str = if raw_path.contains('\\') {
-        format!("'{raw_path}'")
-    } else {
-        format!("\"{raw_path}\"")
-    };
-    let expected = format!(
-        r#"[projects.{path_str}]
-trust_level = "trusted"
-"#
-    );
-    assert_eq!(contents, expected);
-
-    Ok(())
-}
-
-#[test]
-fn test_set_project_trusted_converts_inline_to_explicit() -> anyhow::Result<()> {
-    let project_dir = Path::new("/some/path");
-
-    // Seed config.toml with an inline project entry under [projects]
-    let raw_path = project_dir.to_string_lossy();
-    let path_str = if raw_path.contains('\\') {
-        format!("'{raw_path}'")
-    } else {
-        format!("\"{raw_path}\"")
-    };
-    // Use a quoted key so backslashes don't require escaping on Windows
-    let initial = format!(
-        r#"[projects]
-{path_str} = {{ trust_level = "untrusted" }}
-"#
-    );
-    let mut doc = initial.parse::<DocumentMut>()?;
-
-    // Run the function; it should convert to explicit tables and set trusted
-    set_project_trust_level_inner(&mut doc, project_dir, TrustLevel::Trusted)?;
-
-    let contents = doc.to_string();
-
-    // Assert exact output after conversion to explicit table
-    let expected = format!(
-        r#"[projects]
-
-[projects.{path_str}]
-trust_level = "trusted"
-"#
-    );
-    assert_eq!(contents, expected);
-
-    Ok(())
-}
-
-#[test]
-fn test_set_project_trusted_migrates_top_level_inline_projects_preserving_entries()
--> anyhow::Result<()> {
-    let initial = r#"toplevel = "baz"
-projects = { "/Users/mbolin/code/codex4" = { trust_level = "trusted", foo = "bar" } , "/Users/mbolin/code/codex3" = { trust_level = "trusted" } }
-model = "foo""#;
-    let mut doc = initial.parse::<DocumentMut>()?;
-
-    // Approve a new directory
-    let new_project = Path::new("/Users/mbolin/code/codex2");
-    set_project_trust_level_inner(&mut doc, new_project, TrustLevel::Trusted)?;
-
-    let contents = doc.to_string();
-
-    // Since we created the [projects] table as part of migration, it is kept implicit.
-    // Expect explicit per-project tables, preserving prior entries and appending the new one.
-    let new_project_key = project_trust_key(new_project);
-    let expected = format!(
-        r#"toplevel = "baz"
-model = "foo"
-
-[projects."/Users/mbolin/code/codex4"]
-trust_level = "trusted"
-foo = "bar"
-
-[projects."/Users/mbolin/code/codex3"]
-trust_level = "trusted"
-
-[projects."{new_project_key}"]
-trust_level = "trusted"
-"#
-    );
-    assert_eq!(contents, expected);
-
-    Ok(())
-}
-
-#[cfg(unix)]
-#[tokio::test]
-async fn active_project_preserves_cwd_alias_and_repo_root_precedence() -> anyhow::Result<()> {
-    let tmp = tempdir()?;
-    let project_root = tmp.path().join("project");
-    let alias_root = tmp.path().join("project_alias");
-    std::fs::create_dir_all(&project_root)?;
-    std::os::unix::fs::symlink(&project_root, &alias_root)?;
-
-    let mut config = ConfigToml {
-        projects: Some(HashMap::from([(
-            alias_root.to_string_lossy().to_string(),
-            ProjectConfig {
-                trust_level: Some(TrustLevel::Trusted),
-            },
-        )])),
-        ..Default::default()
-    };
-
-    assert_eq!(
-        config.get_active_project(&project_root, /*repo_root*/ None),
-        None
-    );
-
-    let trusted_root = ProjectConfig {
-        trust_level: Some(TrustLevel::Trusted),
-    };
-    config.projects.as_mut().unwrap().insert(
-        tmp.path().to_string_lossy().into_owned(),
-        trusted_root.clone(),
-    );
-    assert_eq!(
-        config.get_active_project(&project_root, Some(tmp.path())),
-        Some(trusted_root)
-    );
-
-    let empty_cwd = ProjectConfig { trust_level: None };
-    config.projects.as_mut().unwrap().insert(
-        project_root.to_string_lossy().into_owned(),
-        empty_cwd.clone(),
-    );
-    assert_eq!(
-        config.get_active_project(&project_root, Some(tmp.path())),
-        Some(empty_cwd)
-    );
-
-    Ok(())
-}
-
-#[test]
-fn test_set_default_oss_provider() -> std::io::Result<()> {
-    let temp_dir = TempDir::new()?;
-    let codex_home = temp_dir.path();
-    let config_path = codex_home.join(CONFIG_TOML_FILE);
-
-    // Test setting valid provider on empty config
-    set_default_oss_provider(codex_home, OLLAMA_OSS_PROVIDER_ID)?;
-    let content = std::fs::read_to_string(&config_path)?;
-    assert!(content.contains("oss_provider = \"ollama\""));
-
-    // Test updating existing config
-    std::fs::write(&config_path, "model = \"gpt-4\"\n")?;
-    set_default_oss_provider(codex_home, LMSTUDIO_OSS_PROVIDER_ID)?;
-    let content = std::fs::read_to_string(&config_path)?;
-    assert!(content.contains("oss_provider = \"lmstudio\""));
-    assert!(content.contains("model = \"gpt-4\""));
-
-    // Test overwriting existing oss_provider
-    set_default_oss_provider(codex_home, OLLAMA_OSS_PROVIDER_ID)?;
-    let content = std::fs::read_to_string(&config_path)?;
-    assert!(content.contains("oss_provider = \"ollama\""));
-    assert!(!content.contains("oss_provider = \"lmstudio\""));
-
-    // Test invalid provider
-    let result = set_default_oss_provider(codex_home, "invalid_provider");
-    assert!(result.is_err());
-    let error = result.unwrap_err();
-    assert_eq!(error.kind(), std::io::ErrorKind::InvalidInput);
-    assert!(error.to_string().contains("Invalid OSS provider"));
-    assert!(error.to_string().contains("invalid_provider"));
-
-    Ok(())
-}
-
-#[test]
-fn test_set_default_oss_provider_rejects_legacy_ollama_chat_provider() -> std::io::Result<()> {
-    let temp_dir = TempDir::new()?;
-    let codex_home = temp_dir.path();
-
-    let result = set_default_oss_provider(codex_home, LEGACY_OLLAMA_CHAT_PROVIDER_ID);
-    assert!(result.is_err());
-    let error = result.unwrap_err();
-    assert_eq!(error.kind(), std::io::ErrorKind::InvalidInput);
-    assert!(
-        error
-            .to_string()
-            .contains(OLLAMA_CHAT_PROVIDER_REMOVED_ERROR)
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn test_load_config_rejects_legacy_ollama_chat_provider_with_helpful_error()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cfg = ConfigToml {
-        model_provider: Some(LEGACY_OLLAMA_CHAT_PROVIDER_ID.to_string()),
-        ..Default::default()
-    };
-
-    let result = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await;
-    assert!(result.is_err());
-    let error = result.unwrap_err();
-    assert_eq!(error.kind(), std::io::ErrorKind::NotFound);
-    assert!(
-        error
-            .to_string()
-            .contains(OLLAMA_CHAT_PROVIDER_REMOVED_ERROR)
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn test_untrusted_project_gets_workspace_write_sandbox() -> anyhow::Result<()> {
-    let config_with_untrusted = r#"
-[projects."/tmp/test"]
-trust_level = "untrusted"
-"#;
-
-    let cfg = toml::from_str::<ConfigToml>(config_with_untrusted)
-        .expect("TOML deserialization should succeed");
-    let active_project = ProjectConfig {
-        trust_level: Some(TrustLevel::Untrusted),
-    };
-
-    let resolution = derive_legacy_sandbox_policy_for_test(
-        &cfg,
-        /*sandbox_mode_override*/ None,
-        WindowsSandboxLevel::Disabled,
-        Some(&active_project),
-        /*permission_profile_constraint*/ None,
-    )
-    .await;
-
-    // Verify that untrusted projects get WorkspaceWrite (or ReadOnly on Windows due to downgrade)
-    if cfg!(target_os = "windows") {
-        assert!(
-            matches!(resolution, SandboxPolicy::ReadOnly { .. }),
-            "Expected ReadOnly on Windows, got {resolution:?}"
-        );
-    } else {
-        assert!(
-            matches!(resolution, SandboxPolicy::WorkspaceWrite { .. }),
-            "Expected WorkspaceWrite for untrusted project, got {resolution:?}"
-        );
-    }
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn derive_sandbox_policy_falls_back_to_read_only_for_implicit_defaults() -> anyhow::Result<()>
-{
-    let project_dir = TempDir::new()?;
-    let project_path = project_dir.path().to_path_buf();
-    let project_key = project_path.to_string_lossy().to_string();
-    let cfg = ConfigToml {
-        projects: Some(HashMap::from([(
-            project_key,
-            ProjectConfig {
-                trust_level: Some(TrustLevel::Trusted),
-            },
-        )])),
-        ..Default::default()
-    };
-    let active_project = ProjectConfig {
-        trust_level: Some(TrustLevel::Trusted),
-    };
-    let constrained = Constrained::new(PermissionProfile::read_only(), |candidate| {
-        if candidate == &PermissionProfile::read_only() {
-            Ok(())
-        } else {
-            Err(ConstraintError::InvalidValue {
-                field_name: "sandbox_mode",
-                candidate: format!("{candidate:?}"),
-                allowed: "[ReadOnly]".to_string(),
-                requirement_source: RequirementSource::Unknown,
-            })
-        }
-    })?;
-
-    let resolution = derive_legacy_sandbox_policy_for_test(
-        &cfg,
-        /*sandbox_mode_override*/ None,
-        WindowsSandboxLevel::Disabled,
-        Some(&active_project),
-        Some(&constrained),
-    )
-    .await;
-
-    assert_eq!(resolution, SandboxPolicy::new_read_only_policy());
-    Ok(())
-}
-
-#[tokio::test]
-async fn derive_sandbox_policy_preserves_windows_downgrade_for_unsupported_fallback()
--> anyhow::Result<()> {
-    let project_dir = TempDir::new()?;
-    let project_path = project_dir.path().to_path_buf();
-    let project_key = project_path.to_string_lossy().to_string();
-    let cfg = ConfigToml {
-        projects: Some(HashMap::from([(
-            project_key,
-            ProjectConfig {
-                trust_level: Some(TrustLevel::Trusted),
-            },
-        )])),
-        ..Default::default()
-    };
-    let active_project = ProjectConfig {
-        trust_level: Some(TrustLevel::Trusted),
-    };
-    let constrained = Constrained::new(PermissionProfile::workspace_write(), |candidate| {
-        if matches!(
-            candidate,
-            PermissionProfile::Managed {
-                file_system: ManagedFileSystemPermissions::Restricted { entries, .. },
-                ..
-            } if entries
-                    .iter()
-                    .any(|entry| entry.access.can_write())
-        ) {
-            Ok(())
-        } else {
-            Err(ConstraintError::InvalidValue {
-                field_name: "sandbox_mode",
-                candidate: format!("{candidate:?}"),
-                allowed: "[WorkspaceWrite]".to_string(),
-                requirement_source: RequirementSource::Unknown,
-            })
-        }
-    })?;
-
-    let resolution = derive_legacy_sandbox_policy_for_test(
-        &cfg,
-        /*sandbox_mode_override*/ None,
-        WindowsSandboxLevel::Disabled,
-        Some(&active_project),
-        Some(&constrained),
-    )
-    .await;
-
-    if cfg!(target_os = "windows") {
-        assert_eq!(resolution, SandboxPolicy::new_read_only_policy());
-    } else {
-        assert_eq!(resolution, SandboxPolicy::new_workspace_write_policy());
-    }
-    Ok(())
-}
-
-#[test]
-fn test_resolve_oss_provider_explicit_override() {
-    let config_toml = ConfigToml::default();
-    let result = resolve_oss_provider(Some("custom-provider"), &config_toml);
-    assert_eq!(result, Some("custom-provider".to_string()));
-}
-
-#[test]
-fn test_resolve_oss_provider_from_global_config() {
-    let config_toml = ConfigToml {
-        oss_provider: Some("global-provider".to_string()),
-        ..Default::default()
-    };
-
-    let result = resolve_oss_provider(/*explicit_provider*/ None, &config_toml);
-    assert_eq!(result, Some("global-provider".to_string()));
-}
-
-#[test]
-fn test_resolve_oss_provider_none_when_not_configured() {
-    let config_toml = ConfigToml::default();
-    let result = resolve_oss_provider(/*explicit_provider*/ None, &config_toml);
-    assert_eq!(result, None);
-}
-
-#[test]
-fn test_resolve_oss_provider_explicit_overrides_global() {
-    let config_toml = ConfigToml {
-        oss_provider: Some("global-provider".to_string()),
-        ..Default::default()
-    };
-
-    let result = resolve_oss_provider(Some("explicit-provider"), &config_toml);
-    assert_eq!(result, Some("explicit-provider".to_string()));
-}
-
-#[test]
-fn config_toml_deserializes_mcp_oauth_callback_port() {
-    let toml = r#"mcp_oauth_callback_port = 4321"#;
-    let cfg: ConfigToml =
-        toml::from_str(toml).expect("TOML deserialization should succeed for callback port");
-    assert_eq!(cfg.mcp_oauth_callback_port, Some(4321));
-}
-
-#[test]
-fn config_toml_deserializes_mcp_oauth_callback_url() {
-    let toml = r#"mcp_oauth_callback_url = "https://example.com/callback""#;
-    let cfg: ConfigToml =
-        toml::from_str(toml).expect("TOML deserialization should succeed for callback URL");
-    assert_eq!(
-        cfg.mcp_oauth_callback_url.as_deref(),
-        Some("https://example.com/callback")
-    );
-}
-
-#[tokio::test]
-async fn config_loads_mcp_oauth_callback_port_from_toml() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let toml = r#"
-model = "gpt-5.4"
-mcp_oauth_callback_port = 5678
-"#;
-    let cfg: ConfigToml =
-        toml::from_str(toml).expect("TOML deserialization should succeed for callback port");
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(config.mcp_oauth_callback_port, Some(5678));
-    Ok(())
-}
-
-#[tokio::test]
-async fn config_loads_allow_login_shell_from_toml() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cfg: ConfigToml = toml::from_str(
-        r#"
-model = "gpt-5.4"
-allow_login_shell = false
-"#,
-    )
-    .expect("TOML deserialization should succeed for allow_login_shell");
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert!(!config.permissions.allow_login_shell);
-    Ok(())
-}
-
-#[tokio::test]
-async fn config_loads_apps_mcp_product_sku_from_toml() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let toml = r#"
-model = "gpt-5.4"
-apps_mcp_product_sku = "tpp"
-"#;
-    let cfg: ConfigToml =
-        toml::from_str(toml).expect("TOML deserialization should succeed for apps MCP SKU");
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(config.apps_mcp_product_sku.as_deref(), Some("tpp"));
-    Ok(())
-}
-
-#[tokio::test]
-async fn config_loads_cloud_skills_with_legacy_noop() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    for (settings, expected) in [
-        ("", true),
-        ("[cloud.skills]", true),
-        ("[cloud.skills]\nenabled = false", false),
-        ("[cloud.skills]\nenabled = true", true),
-        ("[orchestrator.skills]\nenabled = false", true),
-        ("[orchestrator.skills]\nenabled = true", true),
-        (
-            "[orchestrator.skills]\nenabled = false\n[cloud.skills]",
-            true,
-        ),
-        (
-            "[orchestrator.skills]\nenabled = true\n[cloud.skills]\nenabled = false",
-            false,
-        ),
-        (
-            "[orchestrator.skills]\nenabled = false\n[cloud.skills]\nenabled = true",
-            true,
-        ),
-    ] {
-        let cfg: ConfigToml = toml::from_str(&format!(
-            "model = \"gpt-5.4\"\n{settings}\n[orchestrator.mcp]\nenabled = false"
-        ))
-        .expect("cloud skill settings should deserialize");
-        let config = Config::load_from_base_config_with_overrides(
-            cfg,
-            ConfigOverrides::default(),
-            codex_home.abs(),
-        )
-        .await?;
-
-        assert_eq!(
-            (config.cloud_skill_enabled, config.orchestrator_mcp_enabled),
-            (expected, false),
-            "{settings}"
-        );
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn config_loads_orchestrator_settings_from_toml() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cfg: ConfigToml = toml::from_str(
-        r#"
-model = "gpt-5.4"
-
-[orchestrator.skills]
-enabled = false
-
-[orchestrator.mcp]
-enabled = false
-"#,
-    )
-    .expect("TOML deserialization should succeed for orchestrator settings");
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        (config.cloud_skill_enabled, config.orchestrator_mcp_enabled),
-        (true, false)
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn config_loads_mcp_oauth_callback_url_from_toml() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let toml = r#"
-model = "gpt-5.4"
-mcp_oauth_callback_url = "https://example.com/callback"
-"#;
-    let cfg: ConfigToml =
-        toml::from_str(toml).expect("TOML deserialization should succeed for callback URL");
-
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.mcp_oauth_callback_url.as_deref(),
-        Some("https://example.com/callback")
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn untrusted_parent_repo_with_incomplete_child_git_keeps_unless_trusted_approval_policy()
--> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-    let repo = TempDir::new()?;
-    let cwd = repo.path().join("sub");
-    std::fs::create_dir_all(repo.path().join(".git"))?;
-    std::fs::write(repo.path().join(".git/HEAD"), "ref: refs/heads/main\n")?;
-    std::fs::create_dir_all(cwd.join(".git"))?;
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            projects: Some(HashMap::from([(
-                repo.path().to_string_lossy().to_string(),
-                ProjectConfig {
-                    trust_level: Some(TrustLevel::Untrusted),
-                },
-            )])),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(cwd),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.permissions.approval_policy.value(),
-        AskForApproval::UnlessTrusted
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn test_untrusted_project_gets_unless_trusted_approval_policy() -> anyhow::Result<()> {
-    let codex_home = TempDir::new()?;
-    let test_project_dir = TempDir::new()?;
-    let test_path = test_project_dir.path();
-
-    let config = Config::load_from_base_config_with_overrides(
-        ConfigToml {
-            projects: Some(HashMap::from([(
-                test_path.to_string_lossy().to_string(),
-                ProjectConfig {
-                    trust_level: Some(TrustLevel::Untrusted),
-                },
-            )])),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            cwd: Some(test_path.to_path_buf()),
-            ..Default::default()
-        },
-        codex_home.abs(),
-    )
-    .await?;
-
-    // Verify that untrusted projects get the internal always-prompt policy.
-    assert_eq!(
-        config.permissions.approval_policy.value(),
-        AskForApproval::UnlessTrusted,
-        "Expected UnlessTrusted approval policy for untrusted project"
-    );
-
-    assert_eq!(
-        config.permissions.permission_profile(),
-        &if cfg!(target_os = "windows") {
-            PermissionProfile::read_only()
-        } else {
-            PermissionProfile::workspace_write()
-        }
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn oversized_managed_developer_instructions_are_rejected_during_config_load()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    // The policy text alone fits; rendering its required context markers must not.
-    let instructions = "x".repeat(codex_utils_string::approx_bytes_for_tokens(
-        /*tokens*/ 10_000,
-    ));
-
-    let error = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(format!(
-                "additional_developer_instructions = {instructions:?}"
-            )),
-        )
-        .build()
-        .await
-        .expect_err("oversized managed instructions must fail during config loading");
-
-    assert_eq!(error.kind(), std::io::ErrorKind::InvalidInput);
-    let message = error.to_string();
-    assert!(
-        message.starts_with(
-            "`additional_developer_instructions` from enterprise-managed requirements Base requirements (req_1) exceeds the model-context limit of 10000 estimated tokens"
-        ),
-        "unexpected config-load error: {message}"
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn requirements_disallowing_default_sandbox_falls_back_to_required_default()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"allowed_sandbox_modes = ["read-only"]"#,
-            ),
-        )
-        .build()
-        .await?;
-    assert_eq!(
-        config.permissions.effective_permission_profile(),
-        PermissionProfile::read_only()
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn explicit_sandbox_mode_falls_back_when_disallowed_by_requirements() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"sandbox_mode = "danger-full-access"
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"allowed_sandbox_modes = ["read-only"]"#,
-            ),
-        )
-        .build()
-        .await?;
-    assert_eq!(
-        config.permissions.effective_permission_profile(),
-        PermissionProfile::read_only()
-    );
-    Ok(())
-}
-
-#[test_case::test_case(false; "optional")]
-#[test_case::test_case(true; "required")]
-#[tokio::test]
-async fn local_mxc_preference_preserves_configured_backend(
-    require_mxc: bool,
-) -> anyhow::Result<()> {
-    use codex_sandboxing::SandboxType::WindowsMxc;
-    use codex_sandboxing::SandboxType::WindowsRestrictedToken as RestrictedToken;
-
-    let codex_home = TempDir::new()?;
-    let permission_selection = EffectivePermissionSelection {
-        profiles: None,
-        selected_profile_id: None,
-        persisted_profile_id_was_provided: false,
-        requirements_force_profile_selection: false,
-    };
-    for (prefer, resolved_preference, binding, allow_mxc, mode, expected) in [
-        (true, true, true, true, "unelevated", WindowsMxc),
-        (true, false, true, true, "unelevated", RestrictedToken),
-        (true, false, true, false, "unelevated", RestrictedToken),
-        (true, false, false, true, "unelevated", RestrictedToken),
-        (false, false, true, true, "unelevated", RestrictedToken),
-        (false, false, false, true, "mxc", WindowsMxc),
-    ] {
-        let cfg: ConfigToml = toml::from_str(&format!(
-            "[windows]\nsandbox = {mode:?}\n[features]\nprefer_mxc = {prefer}\n\
-             [features.network_proxy]\nenabled = true\nallow_local_binding = {binding}\n"
-        ))?;
-        std::fs::write(
-            codex_home.path().join(CONFIG_TOML_FILE),
-            toml::to_string(&cfg)?,
-        )?;
-        let loaded = ConfigBuilder::without_managed_config_for_tests()
-            .codex_home(codex_home.path().to_path_buf())
-            .fallback_cwd(Some(codex_home.path().to_path_buf()))
-            .cloud_config_bundle(
-                CloudConfigBundleFixture::loader_with_enterprise_requirement(format!(
-                    "[windows]\nallow_mxc = {allow_mxc}\nrequire_mxc = {require_mxc}\n"
-                )),
-            )
-            .build()
-            .await?;
-        let mut config = Config::rebuild_with_session_layers(
-            &loaded.config_layer_stack,
-            loaded.cwd.to_path_buf(),
-            &loaded.config_layer_stack,
-            loaded.codex_home.clone(),
-        )
-        .await?;
-        let mut caller_config = config.clone();
-        caller_config.config_layer_stack = ConfigLayerStack::default();
-        caller_config.prefer_mxc = false;
-        caller_config.permissions.windows_sandbox_type = RestrictedToken;
-        assert_eq!(
-            caller_config
-                .validate_windows_mxc_requirement_from(&config)
-                .is_err(),
-            cfg!(windows) && require_mxc,
-        );
-        let result = config.validate_windows_mxc_requirement();
-        caller_config.config_layer_stack = config.config_layer_stack.clone();
-        assert_eq!(
-            config
-                .resolve_runtime_refresh(&caller_config, RuntimeConfigRefresh::Mcp)
-                .is_err(),
-            result.is_err(),
-        );
-        if cfg!(windows)
-            && require_mxc
-            && mode != "mxc"
-            && !(prefer && binding && allow_mxc && codex_sandboxing::windows_mxc_available())
-        {
-            let error = result.expect_err("MXC must already be selected");
-            assert_eq!(error.kind(), std::io::ErrorKind::InvalidInput);
-            assert!(error.to_string().contains("windows.require_mxc = true"));
-            continue;
-        }
-        result?;
-        assert_eq!(
-            config_allows_mxc(
-                &config
-                    .config_layer_stack
-                    .requirements()
-                    .windows_sandbox_mode,
-                &permission_selection,
-                /*profiles_are_active*/ false,
-                /*permission_profile*/ None,
-                /*network_requirements*/ None,
-                &cfg,
-                /*enable_network_proxy*/ true,
-            )?,
-            binding && allow_mxc,
-        );
-        assert_eq!(
-            config.prefer_mxc,
-            prefer && binding && allow_mxc && codex_sandboxing::windows_mxc_available(),
-        );
-        // Exercise both resolved decisions independently of the host's native support.
-        config.prefer_mxc = resolved_preference;
-        assert_eq!(
-            (
-                config.windows_sandbox_type_from_config(),
-                config.effective_local_windows_sandbox_type()
-            ),
-            (
-                if mode == "mxc" {
-                    WindowsMxc
-                } else {
-                    RestrictedToken
-                },
-                expected
-            ),
-            "prefer={prefer}, resolved={resolved_preference}, binding={binding}, mode={mode}"
-        );
-    }
-    for sandbox in ["unelevated", "mxc"] {
-        let cfg: ConfigToml = toml::from_str(&format!(
-            "[windows]\nsandbox = {sandbox:?}\nallow_mxc = false\n[features]\nprefer_mxc = true\n"
-        ))?;
-        assert!(!config_allows_mxc(
-            &ConfigRequirements::default().windows_sandbox_mode,
-            &permission_selection,
-            /*profiles_are_active*/ false,
-            /*permission_profile*/ None,
-            /*network_requirements*/ None,
-            &cfg,
-            /*enable_network_proxy*/ false,
-        )?);
-        let result = Config::load_from_base_config_with_overrides(
-            cfg,
-            ConfigOverrides::default(),
-            codex_home.abs(),
-        )
-        .await;
-        if sandbox == "mxc" {
-            assert_eq!(
-                result
-                    .expect_err("explicit MXC must respect the opt-out")
-                    .to_string(),
-                "windows.sandbox = \"mxc\" is not allowed when windows.allow_mxc = false",
-            );
-        } else {
-            assert!(!result?.prefer_mxc);
-        }
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn windows_sandbox_mode_falls_back_when_disallowed_by_requirements() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[windows]
-sandbox = "unelevated"
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"[windows]
-allowed_sandbox_implementations = ["elevated"]
-"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert_eq!(
-        config.permissions.windows_sandbox_mode,
-        Some(codex_config::types::WindowsSandboxModeToml::Elevated)
-    );
-    assert!(
-        config.startup_warnings.iter().any(|warning| warning
-            .contains("Configured value for `windows.sandbox` is disallowed by requirements")),
-        "{:?}",
-        config.startup_warnings
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn danger_full_access_with_never_is_rejected_when_requirements_force_read_only()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"approval_policy = "never"
-sandbox_mode = "danger-full-access"
-"#,
-    )?;
-
-    let err = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"allowed_sandbox_modes = ["read-only"]"#,
-            ),
-        )
-        .build()
-        .await
-        .expect_err("requirements-constrained yolo should require sandbox approval");
-
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(
-        err.to_string(),
-        "`approval_policy = \"never\"` cannot be used because requirements do not allow `sandbox_mode = \"danger-full-access\"`; Codex would fall back to read-only permissions with approvals disabled. Choose an `approval_policy` based on what you need, such as `on-request`, or choose an allowed sandbox mode."
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn named_full_access_profile_with_never_is_rejected_when_requirements_force_read_only()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"approval_policy = "never"
-default_permissions = "dev"
-
-[permissions.dev.filesystem]
-":root" = "write"
-"#,
-    )?;
-
-    let err = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"allowed_sandbox_modes = ["read-only"]"#,
-            ),
-        )
-        .build()
-        .await
-        .expect_err("requirements-constrained full-access profile should require sandbox approval");
-
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(
-        err.to_string(),
-        "`approval_policy = \"never\"` cannot be used because requirements do not allow `sandbox_mode = \"danger-full-access\"`; Codex would fall back to read-only permissions with approvals disabled. Choose an `approval_policy` based on what you need, such as `on-request`, or choose an allowed sandbox mode."
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn permission_profile_override_falls_back_when_disallowed_by_requirements()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        "[features.network_proxy]\nenabled = true\nproxy_url = 'http://127.0.0.1:43128'\n",
-    )?;
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .harness_overrides(ConfigOverrides {
-            permission_profile: Some(PermissionProfile::Disabled),
-            ..Default::default()
-        })
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"allowed_sandbox_modes = ["read-only"]"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert_eq!(
-        config.permissions.effective_permission_profile(),
-        PermissionProfile::read_only()
-    );
-    // Prepare the proxy while the candidate permits network, before fallback.
-    let expected_network = NetworkProxySpec::from_config_and_constraints(
-        NetworkProxyConfig {
-            enabled: true,
-            proxy_url: "http://127.0.0.1:43128".to_string(),
-            ..Default::default()
-        },
-        /*requirements*/ None,
-        &PermissionProfile::read_only(),
-    )?;
-    assert_eq!(config.permissions.network, Some(expected_network));
-    Ok(())
-}
-
-#[tokio::test]
-async fn active_profile_is_cleared_when_requirements_force_fallback() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    for overrides in [
-        ConfigOverrides {
-            default_permissions: Some(BUILT_IN_PERMISSION_PROFILE_DANGER_FULL_ACCESS.to_string()),
-            ..Default::default()
-        },
-        ConfigOverrides {
-            persisted_permission_profile_id: Some(
-                BUILT_IN_PERMISSION_PROFILE_DANGER_FULL_ACCESS.to_string(),
-            ),
-            ..Default::default()
-        },
-    ] {
-        let config = ConfigBuilder::without_managed_config_for_tests()
-            .codex_home(codex_home.path().to_path_buf())
-            .fallback_cwd(Some(codex_home.path().to_path_buf()))
-            .harness_overrides(overrides)
-            .cloud_config_bundle(
-                CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                    r#"allowed_sandbox_modes = ["read-only"]"#,
-                ),
-            )
-            .build()
-            .await?;
-
-        assert_eq!(
-            config.permissions.effective_permission_profile(),
-            PermissionProfile::read_only()
-        );
-        assert_eq!(config.permissions.active_permission_profile(), None);
-        assert!(
-            config
-                .startup_warnings
-                .iter()
-                .any(|warning| warning.contains(
-                    "Configured value for `permission_profile` is disallowed by requirements"
-                )),
-            "{:?}",
-            config.startup_warnings
-        );
-    }
-    Ok(())
-}
-
-#[tokio::test]
-async fn bypass_hook_trust_adds_startup_warning() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .harness_overrides(ConfigOverrides {
-            bypass_hook_trust: Some(true),
-            ..Default::default()
-        })
-        .build()
-        .await?;
-
-    assert!(
-        config.startup_warnings.iter().any(|warning| warning
-            == "`--dangerously-bypass-hook-trust` is enabled. Enabled hooks may run without review for this invocation."),
-        "{:?}",
-        config.startup_warnings
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn permission_profile_override_preserves_split_write_roots() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let cwd = codex_home.path().join("workspace");
-    let outside_root = codex_home.path().join("outside-write");
-    std::fs::create_dir_all(&cwd)?;
-    std::fs::create_dir_all(&outside_root)?;
-    let outside_root =
-        AbsolutePathBuf::from_absolute_path(outside_root).expect("outside root is absolute");
-    let file_system_sandbox_policy = FileSystemSandboxPolicy::restricted(vec![
-        FileSystemSandboxEntry {
-            path: FileSystemPath::Special {
-                value: FileSystemSpecialPath::Root,
-            },
-            access: FileSystemAccessMode::Read,
-            missing_path_behavior: None,
-        },
-        FileSystemSandboxEntry {
-            path: FileSystemPath::Path {
-                path: outside_root.clone().into(),
-            },
-            access: FileSystemAccessMode::Write,
-            missing_path_behavior: None,
-        },
-    ]);
-    let permission_profile = PermissionProfile::from_runtime_permissions_with_enforcement(
-        SandboxEnforcement::Managed,
-        &file_system_sandbox_policy,
-        NetworkSandboxPolicy::Restricted,
-    );
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(cwd))
-        .harness_overrides(ConfigOverrides {
-            permission_profile: Some(permission_profile),
-            ..Default::default()
-        })
-        .build()
-        .await?;
-
-    assert!(
-        config
-            .permissions
-            .file_system_sandbox_policy()
-            .can_write_local_path_with_cwd(outside_root.as_path(), config.cwd.as_path())
-    );
-    assert_eq!(
-        config.permissions.network_sandbox_policy(),
-        NetworkSandboxPolicy::Restricted
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn requirements_web_search_mode_overrides_danger_full_access_default() -> std::io::Result<()>
-{
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"sandbox_mode = "danger-full-access"
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"allowed_web_search_modes = ["cached"]"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert_eq!(config.web_search_mode.value(), WebSearchMode::Cached);
-    assert_eq!(
-        resolve_web_search_mode_for_turn(
-            &config.web_search_mode,
-            config.web_search_mode_was_explicit,
-            &config.permissions.effective_permission_profile(),
-            ProviderCapabilities::default(),
-        ),
-        WebSearchMode::Cached,
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn requirements_disallowing_default_approval_falls_back_to_required_default()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let workspace = TempDir::new()?;
-    let workspace_key = workspace.path().to_string_lossy().replace('\\', "\\\\");
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        format!(
-            r#"
-[projects."{workspace_key}"]
-trust_level = "untrusted"
-"#
-        ),
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(workspace.path().to_path_buf()))
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"allowed_approval_policies = ["on-request"]"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert_eq!(
-        config.permissions.approval_policy.value(),
-        AskForApproval::OnRequest
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn explicit_untrusted_approval_policy_is_rejected() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"approval_policy = "untrusted"
-"#,
-    )?;
-
-    let error = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await
-        .expect_err("untrusted approval policy should be rejected");
-    assert!(
-        error
-            .to_string()
-            .contains("approval_policy = \"untrusted\" is no longer supported"),
-        "unexpected error: {error}"
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn feature_requirements_normalize_effective_feature_values() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"
-[features]
-view_image = true
-shell_tool = false
-use_xaa = true
-"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert!(config.features.enabled(Feature::ViewImage));
-    assert!(!config.features.enabled(Feature::ShellTool));
-    assert!(config.features.enabled(Feature::UseXaa));
-    assert!(
-        !config
-            .startup_warnings
-            .iter()
-            .any(|warning| warning.contains("Configured value for `features`")),
-        "{:?}",
-        config.startup_warnings
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn feature_requirements_can_still_disable_unified_exec() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        "[features]\nuse_xaa = true\n",
-    )?;
-
-    let mut config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"
-[features]
-unified_exec = false
-shell_tool = true
-use_xaa = false
-"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert!(!config.features.enabled(Feature::UnifiedExec));
-    assert!(config.features.enabled(Feature::ShellTool));
-    assert!(!config.features.enabled(Feature::UseXaa));
-    assert!(
-        !config
-            .startup_warnings
-            .iter()
-            .any(|warning| warning.contains("Ignoring unknown `features` requirement")),
-        "{:?}",
-        config.startup_warnings
-    );
-
-    config
-        .features
-        .enable(Feature::UnifiedExec)
-        .expect("managed feature mutations should normalize successfully");
-    assert!(!config.features.enabled(Feature::UnifiedExec));
-    assert!(config.features.enabled(Feature::ShellTool));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn feature_requirements_auto_review_disables_guardian_approval() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"
-[features]
-auto_review = false
-"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert!(!config.features.enabled(Feature::GuardianApproval));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn browser_feature_requirements_are_valid() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"
-[features]
-in_app_browser = false
-browser_annotation_api = false
-browser_use = false
-browser_use_full_cdp_access = false
-"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert!(!config.features.enabled(Feature::InAppBrowser));
-    assert!(!config.features.enabled(Feature::BrowserAnnotationApi));
-    assert!(!config.features.enabled(Feature::BrowserUse));
-    assert!(!config.features.enabled(Feature::BrowserUseFullCdpAccess));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn in_app_chat_feature_requirements_are_valid() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"
-[features]
-in_app_chat = false
-"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert!(!config.features.enabled(Feature::InAppChat));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn in_app_dictation_feature_requirements_are_valid() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"
-[features]
-in_app_dictation = false
-"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert!(!config.features.enabled(Feature::InAppDictation));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn in_app_local_automation_feature_requirements_are_valid() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"
-[features]
-in_app_local_automation = false
-"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert!(!config.features.enabled(Feature::InAppLocalAutomation));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn explicit_feature_config_is_normalized_by_requirements() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"
-[features]
-view_image = false
-shell_tool = true
-guardianv3.shadow_enabled = true
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"
-[features]
-view_image = true
-shell_tool = false
-"guardianv3.shadow_enabled" = false
-"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert!(config.features.enabled(Feature::ViewImage));
-    assert!(!config.features.enabled(Feature::ShellTool));
-    assert!(!config.features.enabled(Feature::GuardianV3Shadow));
-    assert!(
-        !config
-            .startup_warnings
-            .iter()
-            .any(|warning| warning.contains("Configured value for `features`")),
-        "{:?}",
-        config.startup_warnings
-    );
-
-    Ok(())
-}
-
-#[test_case::test_case(Feature::Personality; "personality")]
-#[test_case::test_case(Feature::GuardianThreadContext; "guardian thread context")]
-#[test_case::test_case(Feature::Worktrees; "worktrees")]
-#[test_case::test_case(Feature::RealtimeConversation; "realtime conversation")]
-#[test_case::test_case(Feature::ShellZshFork; "shell zsh fork")]
-#[test_case::test_case(Feature::UnifiedExecZshFork; "unified exec zsh fork")]
-fn retired_feature_requirements_do_not_pin_configured_values(
-    feature: Feature,
-) -> std::io::Result<()> {
-    let key = feature.key();
-    for (configured, required) in [(true, false), (false, true)] {
-        let cfg: ConfigToml = toml::from_str(&format!(
-            "[features]\n\"{key}\" = {configured}\nshell_tool = false\n"
-        ))
-        .expect("valid config");
-        let requirement = Sourced::new(
-            FeatureRequirementsToml {
-                entries: BTreeMap::from([
-                    (key.to_string(), required),
-                    ("shell_tool".to_string(), false),
-                ]),
-                ..Default::default()
-            },
-            RequirementSource::EnterpriseManaged {
-                id: "enterprise-id".to_string(),
-                name: "enterprise".to_string(),
-            },
-        );
-        validate_feature_requirements_for_config_toml(&cfg, Some(&requirement))?;
-
-        let configured_features = Features::from_sources(
-            FeatureConfigSource {
-                features: cfg.features.as_ref(),
-                ..Default::default()
-            },
-            FeatureConfigSource::default(),
-            FeatureOverrides::default(),
-        );
-        let mut warnings = Vec::new();
-        let features = ManagedFeatures::from_configured_with_warnings(
-            configured_features,
-            Some(requirement),
-            &mut warnings,
-        )?;
-        assert_eq!(
-            (
-                features.enabled(feature),
-                features.enabled(Feature::ShellTool),
-                warnings.len(),
-            ),
-            (
-                Features::with_defaults().enabled(feature),
-                false,
-                usize::from(feature != Feature::Personality),
-            ),
-        );
-        if matches!(feature, Feature::Worktrees | Feature::RealtimeConversation) {
-            assert!(
-                warnings[0].contains(&format!("Ignoring removed `features` requirement `{key}`"))
-            );
-            assert!(warnings[0].contains("enterprise"));
-            assert!(warnings[0].contains("availability no longer depends on this feature flag"));
-        }
-    }
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn approvals_reviewer_defaults_to_manual_only_without_guardian_feature() -> std::io::Result<()>
-{
-    let codex_home = TempDir::new()?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-
-    assert_eq!(config.approvals_reviewer, ApprovalsReviewer::User);
-    Ok(())
-}
-
-#[tokio::test]
-async fn prompt_instruction_blocks_can_be_disabled_from_config() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"include_permissions_instructions = false
-include_apps_instructions = false
-include_collaboration_mode_instructions = false
-include_environment_context = false
-include_environment_context_time = false
-
-[skills]
-include_instructions = false
-"#,
-    )?;
-
-    let config = ConfigBuilder::default()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-
-    assert!(!config.include_permissions_instructions);
-    assert!(!config.include_apps_instructions);
-    assert!(!config.include_collaboration_mode_instructions);
-    assert!(!config.include_skill_instructions);
-    assert!(!config.include_environment_context);
-    assert!(!config.include_environment_context_time);
-    Ok(())
-}
-
-#[tokio::test]
-async fn approvals_reviewer_stays_manual_only_when_guardian_feature_is_enabled()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[features]
-guardian_approval = true
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-
-    assert_eq!(config.approvals_reviewer, ApprovalsReviewer::User);
-    Ok(())
-}
-
-#[tokio::test]
-async fn approvals_reviewer_can_be_set_in_config_without_guardian_approval() -> std::io::Result<()>
-{
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"approvals_reviewer = "user"
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-
-    assert_eq!(config.approvals_reviewer, ApprovalsReviewer::User);
-    Ok(())
-}
-
-#[tokio::test]
-async fn requirements_disallowing_default_approvals_reviewer_falls_back_to_required_default()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"allowed_approvals_reviewers = ["guardian_subagent"]"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert_eq!(config.approvals_reviewer, ApprovalsReviewer::AutoReview);
-    Ok(())
-}
-
-#[tokio::test]
-async fn root_approvals_reviewer_falls_back_when_disallowed_by_requirements() -> std::io::Result<()>
-{
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"approvals_reviewer = "user"
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"allowed_approvals_reviewers = ["guardian_subagent"]"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert_eq!(config.approvals_reviewer, ApprovalsReviewer::AutoReview);
-    assert!(
-        config.startup_warnings.iter().any(|warning| {
-            warning
-                .contains("Configured value for `approvals_reviewer` is disallowed by requirements")
-        }),
-        "{:?}",
-        config.startup_warnings
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn profile_approvals_reviewer_falls_back_when_disallowed_by_requirements()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let selected_config = codex_home.path().join("default.config.toml");
-    std::fs::write(
-        &selected_config,
-        r#"approvals_reviewer = "user"
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .loader_overrides(LoaderOverrides {
-            user_config_path: Some(selected_config.abs()),
-            user_config_profile: Some("default".parse().expect("profile-v2 name")),
-            ..LoaderOverrides::without_managed_config_for_tests()
-        })
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"allowed_approvals_reviewers = ["guardian_subagent"]"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert_eq!(config.approvals_reviewer, ApprovalsReviewer::AutoReview);
-    Ok(())
-}
-
-#[tokio::test]
-async fn approvals_reviewer_preserves_valid_user_choice_when_allowed_by_requirements()
--> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"approvals_reviewer = "guardian_subagent"
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"allowed_approvals_reviewers = ["user", "guardian_subagent"]"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert_eq!(config.approvals_reviewer, ApprovalsReviewer::AutoReview);
-    assert!(
-        config
-            .startup_warnings
-            .iter()
-            .all(|warning| !warning.contains("approvals_reviewer")),
-        "{:?}",
-        config.startup_warnings
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn smart_approvals_alias_is_ignored() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[features]
-smart_approvals = true
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-
-    assert!(config.features.enabled(Feature::GuardianApproval));
-    assert_eq!(config.approvals_reviewer, ApprovalsReviewer::User);
-
-    let serialized = tokio::fs::read_to_string(codex_home.path().join(CONFIG_TOML_FILE)).await?;
-    assert!(serialized.contains("smart_approvals = true"));
-    assert!(!serialized.contains("guardian_approval"));
-    assert!(!serialized.contains("approvals_reviewer"));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn multi_agent_v2_config_from_feature_table() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[features.multi_agent_v2]
-enabled = true
-max_concurrent_threads_per_session = 5
-min_wait_timeout_ms = 2500
-max_wait_timeout_ms = 120000
-default_wait_timeout_ms = 30000
-usage_hint_text = "Custom delegation guidance."
-root_agent_usage_hint_text = "Root guidance."
-subagent_usage_hint_text = "Subagent guidance."
-subagent_developer_instructions = "  Delegate carefully.  "
-preserve_fork_prefix = false
-multi_agent_mode_hint_text = "Custom mode guidance."
-tool_namespace = "agents"
-hide_spawn_agent_metadata = true
-expose_spawn_agent_model_overrides = false
-wait_agent_enabled = false
-interrupt_at_item_boundary = true
-disable_native_tools = true
-disable_direct_message = true
-message_board_in_memory = true
-non_code_mode_only = true
-
-[agents]
-max_concurrent_threads_per_session = 9
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-
-    assert!(config.features.enabled(Feature::MultiAgentV2));
-    assert_eq!(config.multi_agent_v2.max_concurrent_threads_per_session, 5);
-    assert_eq!(config.multi_agent_v2.min_wait_timeout_ms, 2500);
-    assert_eq!(config.multi_agent_v2.max_wait_timeout_ms, 120000);
-    assert_eq!(config.multi_agent_v2.default_wait_timeout_ms, 30000);
-    assert_eq!(
-        (
-            config.agent_max_threads,
-            config.effective_agent_max_threads(MultiAgentVersion::V2)
-        ),
-        (Some(9), Some(4))
-    );
-    assert_eq!(
-        config.multi_agent_v2.usage_hint_text.as_deref(),
-        Some("Custom delegation guidance.")
-    );
-    assert_eq!(
-        config.multi_agent_v2.root_agent_usage_hint_text.as_deref(),
-        Some("Root guidance.")
-    );
-    assert_eq!(
-        config.multi_agent_v2.subagent_usage_hint_text.as_deref(),
-        Some("Subagent guidance.")
-    );
-    assert_eq!(
-        config
-            .multi_agent_v2
-            .subagent_developer_instructions
-            .as_deref(),
-        Some("Delegate carefully.")
-    );
-    assert_eq!(
-        config.multi_agent_v2.multi_agent_mode_hint_text.as_deref(),
-        Some("Custom mode guidance.")
-    );
-    assert_eq!(
-        config.multi_agent_v2.tool_namespace.as_deref(),
-        Some("agents")
-    );
-    assert!(config.multi_agent_v2.hide_spawn_agent_metadata);
-    assert!(!config.multi_agent_v2.preserve_fork_prefix);
-    assert!(!config.multi_agent_v2.expose_spawn_agent_model_overrides);
-    assert!(!config.multi_agent_v2.wait_agent_enabled);
-    assert!(config.multi_agent_v2.interrupt_at_item_boundary);
-    assert!(config.multi_agent_v2.disable_native_tools);
-    assert!(config.multi_agent_v2.disable_direct_message);
-    assert!(config.multi_agent_v2.message_board_in_memory);
-    assert!(config.multi_agent_v2.non_code_mode_only);
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn multi_agent_v2_default_session_thread_cap_counts_root() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[features.multi_agent_v2]
-enabled = true
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-
-    assert_eq!(
-        config.multi_agent_v2,
-        resolve_multi_agent_v2_config(&ConfigToml::default())
-    );
-    assert_eq!(
-        (
-            config.agent_max_threads,
-            config.effective_agent_max_threads(MultiAgentVersion::V2)
-        ),
-        (None, Some(3))
-    );
-
-    Ok(())
-}
-
-#[test]
-fn multi_agent_v2_default_usage_hints_use_configured_thread_cap() {
-    let config_toml = toml::from_str(
-        r#"[features.multi_agent_v2]
-enabled = true
-max_concurrent_threads_per_session = 17
-"#,
-    )
-    .expect("multi-agent v2 config should parse");
-
-    let config = resolve_multi_agent_v2_config(&config_toml);
-    let concurrency_guidance = "There are 17 available concurrency slots, meaning that up to 17 agents can be active at once, including you.";
-    let messages = ResolvedModelMessages::bundled().multi_agent();
-    assert!(config.wait_agent_enabled);
-    for wait_agent_enabled in [true, false] {
-        let mut config = config.clone();
-        config.wait_agent_enabled = wait_agent_enabled;
-        let usage_hints = resolve_usage_hints(
-            &config, messages, /*omit_update_plan_instructions*/ false,
-        );
-        for hint in [usage_hints.root, usage_hints.subagent] {
-            let hint = hint
-                .expect("default usage hints should be present")
-                .body()
-                .expect_text();
-            assert!(hint.contains(concurrency_guidance));
-            assert_eq!(
-                hint.contains("When calling `wait_agent`, prefer longer waits"),
-                wait_agent_enabled
-            );
-        }
-    }
-
-    let mut empty_messages = messages;
-    empty_messages.root = ResolvedMessage::Catalog("");
-    empty_messages.subagent = ResolvedMessage::Catalog("");
-    let usage_hints = resolve_usage_hints(
-        &config,
-        empty_messages,
-        /*omit_update_plan_instructions*/ false,
-    );
-    assert!(usage_hints.root.is_none() && usage_hints.subagent.is_none());
-}
-
-#[test_case::test_case(false; "native_tools")]
-#[test_case::test_case(true; "native_tools_disabled")]
-fn multi_agent_v2_model_override_exposure_preserves_configured_usage_hints(
-    disable_native_tools: bool,
-) {
-    let config_toml = toml::from_str(
-        r###"[features.multi_agent_v2]
-enabled = true
-root_agent_usage_hint_text = "## Plan tool\nRoot guidance."
-subagent_usage_hint_text = "## `update_plan`\nSubagent guidance."
-expose_spawn_agent_model_overrides = true
-"###,
-    )
-    .expect("multi-agent v2 config should parse");
-
-    let mut config = resolve_multi_agent_v2_config(&config_toml);
-    config.disable_native_tools = disable_native_tools;
-    assert!(config.expose_spawn_agent_model_overrides);
-    assert_eq!(
-        config.root_agent_usage_hint_text.as_deref(),
-        Some("## Plan tool\nRoot guidance.")
-    );
-    assert_eq!(
-        config.subagent_usage_hint_text.as_deref(),
-        Some("## `update_plan`\nSubagent guidance.")
-    );
-    let mut messages = ResolvedModelMessages::bundled().multi_agent();
-    messages.root = ResolvedMessage::Catalog("Catalog root base.");
-    messages.subagent = ResolvedMessage::Catalog("Catalog subagent base.");
-    let usage_hints = resolve_usage_hints(
-        &config, messages, /*omit_update_plan_instructions*/ true,
-    );
-    assert_eq!(
-        (
-            usage_hints.root.map(|hint| hint.body().expect_text()),
-            usage_hints.subagent.map(|hint| hint.body().expect_text()),
-        ),
-        (
-            Some("## Plan tool\nRoot guidance.".to_string()),
-            Some("## `update_plan`\nSubagent guidance.".to_string()),
-        )
-    );
-}
-
-#[test]
-fn multi_agent_v2_disabled_native_tools_keep_only_concurrency() {
-    let mut config = resolve_multi_agent_v2_config(&ConfigToml::default());
-    config.disable_native_tools = true;
-    config.max_concurrent_threads_per_session = 17;
-    let mut messages = ResolvedModelMessages::bundled().multi_agent();
-    for catalog_override in [false, true] {
-        if catalog_override {
-            messages.root = ResolvedMessage::Catalog("Catalog root base.");
-            messages.subagent = ResolvedMessage::Catalog("Catalog subagent base.");
-        }
-        let usage_hints = resolve_usage_hints(
-            &config, messages, /*omit_update_plan_instructions*/ false,
-        );
-        let expected = Some(
-            crate::context::MultiAgentRoleInstructions::concurrency_only(
-                /*max_concurrency*/ 17,
-            ),
-        );
-        assert_eq!(usage_hints.root, expected);
-        assert_eq!(usage_hints.subagent, expected);
-    }
-}
-
-#[test]
-fn multi_agent_v2_exposes_model_overrides_by_default() {
-    let config_toml =
-        toml::from_str(r#"[features.multi_agent_v2]"#).expect("multi-agent v2 config should parse");
-
-    let mut config = resolve_multi_agent_v2_config(&config_toml);
-    assert!(config.expose_spawn_agent_model_overrides);
-    let messages = ResolvedModelMessages::bundled().multi_agent();
-    let usage_hints = resolve_usage_hints(
-        &config, messages, /*omit_update_plan_instructions*/ false,
-    );
-    config.expose_spawn_agent_model_overrides = false;
-    let usage_hints_without_model_overrides = resolve_usage_hints(
-        &config, messages, /*omit_update_plan_instructions*/ false,
-    );
-
-    for (hint, hint_without_model_overrides) in [
-        (usage_hints.root, usage_hints_without_model_overrides.root),
-        (
-            usage_hints.subagent,
-            usage_hints_without_model_overrides.subagent,
-        ),
-    ] {
-        let hint = hint
-            .expect("default usage hints should be present")
-            .body()
-            .expect_text();
-        let hint_without_model_overrides = hint_without_model_overrides
-            .expect("default usage hints should be present without model overrides")
-            .body()
-            .expect_text();
-
-        let model_override_guidance = hint
-            .strip_prefix(hint_without_model_overrides.as_str())
-            .expect("model-override guidance should extend the base usage hint");
-        for required_fragment in [
-            "Full-history forks",
-            "`fork_turns`",
-            "`model`",
-            "`reasoning_effort`",
-        ] {
-            assert!(
-                model_override_guidance.contains(required_fragment),
-                "model-override guidance should contain {required_fragment}"
-            );
-        }
-    }
-}
-
-#[tokio::test]
-async fn multi_agent_v2_allows_disabled_wait_agent_without_sleep_tool() -> std::io::Result<()> {
-    for config_toml in [
-        r#"
-[features.multi_agent_v2]
-enabled = true
-wait_agent_enabled = false
-"#,
-        r#"
-[features.multi_agent_v2]
-enabled = true
-wait_agent_enabled = false
-
-[features.current_time_reminder]
-enabled = true
-sleep_tool = false
-"#,
-        r#"
-[features.multi_agent_v2]
-enabled = true
-wait_agent_enabled = false
-
-[features.current_time_reminder]
-enabled = false
-sleep_tool = true
-"#,
-    ] {
-        let codex_home = tempdir()?;
-        let config_toml = toml::from_str(config_toml).expect("TOML should deserialize");
-        let config = Config::load_from_base_config_with_overrides(
-            config_toml,
-            ConfigOverrides::default(),
-            codex_home.abs(),
-        )
-        .await?;
-
-        assert!(!config.multi_agent_v2.wait_agent_enabled);
-    }
-
-    Ok(())
-}
-
-#[test]
-fn multi_agent_v2_preserves_empty_mode_hint_override() {
-    let config_toml = toml::from_str(
-        r#"[features.multi_agent_v2]
-multi_agent_mode_hint_text = ""
-subagent_developer_instructions = "  \t  "
-"#,
-    )
-    .expect("multi-agent v2 config should parse");
-
-    let expected = MultiAgentV2Config {
-        subagent_developer_instructions: Some(String::new()),
-        multi_agent_mode_hint_text: Some(String::new()),
-        ..resolve_multi_agent_v2_config(&ConfigToml::default())
-    };
-    assert_eq!(resolve_multi_agent_v2_config(&config_toml), expected);
-}
-
-#[tokio::test]
-async fn multi_agent_v2_empty_usage_hint_overrides_are_preserved() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[features.multi_agent_v2]
-enabled = true
-root_agent_usage_hint_text = ""
-subagent_usage_hint_text = ""
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-
-    let mut messages = ResolvedModelMessages::bundled().multi_agent();
-    messages.root = ResolvedMessage::Catalog("catalog root");
-    messages.subagent = ResolvedMessage::Catalog("catalog subagent");
-    let usage_hints = resolve_usage_hints(
-        &config.multi_agent_v2,
-        messages,
-        /*omit_update_plan_instructions*/ false,
-    );
-    assert_eq!(
-        (
-            config.multi_agent_v2.root_agent_usage_hint_text.as_deref(),
-            config.multi_agent_v2.subagent_usage_hint_text.as_deref(),
-            usage_hints.root,
-            usage_hints.subagent,
-        ),
-        (Some(""), Some(""), None, None)
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn multi_agent_v2_uses_agents_max_concurrent_threads_per_session() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[features.multi_agent_v2]
-enabled = true
-
-[agents]
-max_concurrent_threads_per_session = 7
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-    assert_eq!(
-        (
-            config.multi_agent_v2.max_concurrent_threads_per_session,
-            config.effective_agent_max_threads(MultiAgentVersion::V2),
-        ),
-        (8, Some(7))
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn catalog_v2_allows_agents_thread_limit_when_feature_disabled() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[features.multi_agent_v2]
-enabled = false
-
-[agents]
-max_concurrent_threads_per_session = 3
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-
-    assert_eq!(
-        (
-            config.multi_agent_v2.max_concurrent_threads_per_session,
-            config.effective_agent_max_threads(MultiAgentVersion::V2),
-        ),
-        (4, Some(3))
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn multi_agent_v2_rejects_invalid_wait_timeouts() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[features.multi_agent_v2]
-enabled = true
-min_wait_timeout_ms = 0
-max_wait_timeout_ms = 0
-default_wait_timeout_ms = 0
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-
-    assert_eq!(config.multi_agent_v2.min_wait_timeout_ms, 0);
-    assert_eq!(config.multi_agent_v2.max_wait_timeout_ms, 0);
-    assert_eq!(config.multi_agent_v2.default_wait_timeout_ms, 0);
-
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[features.multi_agent_v2]
-enabled = true
-min_wait_timeout_ms = -1
-"#,
-    )?;
-
-    let err = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await
-        .expect_err("negative min_wait_timeout_ms should be rejected");
-
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(
-        err.to_string(),
-        "features.multi_agent_v2.min_wait_timeout_ms must be at least 0"
-    );
-
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[features.multi_agent_v2]
-enabled = true
-min_wait_timeout_ms = 3600001
-"#,
-    )?;
-
-    let err = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await
-        .expect_err("too large min_wait_timeout_ms should be rejected");
-
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(
-        err.to_string(),
-        "features.multi_agent_v2.min_wait_timeout_ms must be at most 3600000"
-    );
-
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[features.multi_agent_v2]
-enabled = true
-max_wait_timeout_ms = -1
-"#,
-    )?;
-
-    let err = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await
-        .expect_err("negative max_wait_timeout_ms should be rejected");
-
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(
-        err.to_string(),
-        "features.multi_agent_v2.max_wait_timeout_ms must be at least 0"
-    );
-
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[features.multi_agent_v2]
-enabled = true
-max_wait_timeout_ms = 3600001
-"#,
-    )?;
-
-    let err = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await
-        .expect_err("too large max_wait_timeout_ms should be rejected");
-
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(
-        err.to_string(),
-        "features.multi_agent_v2.max_wait_timeout_ms must be at most 3600000"
-    );
-
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[features.multi_agent_v2]
-enabled = true
-default_wait_timeout_ms = -1
-"#,
-    )?;
-
-    let err = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await
-        .expect_err("negative default_wait_timeout_ms should be rejected");
-
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(
-        err.to_string(),
-        "features.multi_agent_v2.default_wait_timeout_ms must be at least 0"
-    );
-
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[features.multi_agent_v2]
-enabled = true
-min_wait_timeout_ms = 1000
-max_wait_timeout_ms = 500
-"#,
-    )?;
-
-    let err = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await
-        .expect_err("min greater than max should be rejected");
-
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(
-        err.to_string(),
-        "features.multi_agent_v2.min_wait_timeout_ms must be at most features.multi_agent_v2.max_wait_timeout_ms"
-    );
-
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[features.multi_agent_v2]
-enabled = true
-min_wait_timeout_ms = 1000
-max_wait_timeout_ms = 2000
-default_wait_timeout_ms = 500
-"#,
-    )?;
-
-    let err = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await
-        .expect_err("default less than min should be rejected");
-
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(
-        err.to_string(),
-        "features.multi_agent_v2.default_wait_timeout_ms must be at least features.multi_agent_v2.min_wait_timeout_ms"
-    );
-
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[features.multi_agent_v2]
-enabled = true
-min_wait_timeout_ms = 1000
-max_wait_timeout_ms = 2000
-default_wait_timeout_ms = 2500
-"#,
-    )?;
-
-    let err = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await
-        .expect_err("default greater than max should be rejected");
-
-    assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-    assert_eq!(
-        err.to_string(),
-        "features.multi_agent_v2.default_wait_timeout_ms must be at most features.multi_agent_v2.max_wait_timeout_ms"
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn multi_agent_v2_rejects_invalid_tool_namespace() -> std::io::Result<()> {
-    for (namespace, expected_message) in [
-        (
-            "bad namespace",
-            "features.multi_agent_v2.tool_namespace must match ^[a-zA-Z0-9_-]+$",
-        ),
-        (
-            "functions",
-            "features.multi_agent_v2.tool_namespace uses a reserved namespace: functions",
-        ),
-    ] {
-        let codex_home = TempDir::new()?;
-        std::fs::write(
-            codex_home.path().join(CONFIG_TOML_FILE),
-            format!(
-                r#"[features.multi_agent_v2]
-enabled = true
-tool_namespace = "{namespace}"
-"#
-            ),
-        )?;
-
-        let err = ConfigBuilder::without_managed_config_for_tests()
-            .codex_home(codex_home.path().to_path_buf())
-            .fallback_cwd(Some(codex_home.path().to_path_buf()))
-            .build()
-            .await
-            .expect_err("invalid multi_agent_v2 tool namespace should fail");
-        assert_eq!(err.kind(), std::io::ErrorKind::InvalidInput);
-        assert_eq!(err.to_string(), expected_message);
-    }
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn multi_agent_v2_session_thread_cap_one_disallows_subagents() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"[features.multi_agent_v2]
-enabled = true
-max_concurrent_threads_per_session = 1
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .build()
-        .await?;
-
-    assert_eq!(config.multi_agent_v2.max_concurrent_threads_per_session, 1);
-    assert_eq!(
-        (
-            config.agent_max_threads,
-            config.effective_agent_max_threads(MultiAgentVersion::V2)
-        ),
-        (None, Some(0))
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn feature_requirements_normalize_runtime_feature_mutations() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let mut config = ConfigBuilder::default()
-        .codex_home(codex_home.path().to_path_buf())
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"
-[features]
-view_image = true
-shell_tool = false
-"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    let mut requested = config.features.get().clone();
-    requested
-        .disable(Feature::ViewImage)
-        .enable(Feature::ShellTool);
-    assert!(config.features.can_set(&requested).is_ok());
-    config
-        .features
-        .set(requested)
-        .expect("managed feature mutations should normalize successfully");
-
-    assert!(config.features.enabled(Feature::ViewImage));
-    assert!(!config.features.enabled(Feature::ShellTool));
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn feature_requirements_warn_on_collab_legacy_alias() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"
-[features]
-collab = true
-"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert!(config.features.enabled(Feature::Collab));
-    assert!(
-        config.startup_warnings.iter().any(|warning| {
-            warning.contains("Using legacy `features` requirement `collab`")
-                && warning.contains("prefer canonical feature key `multi_agent`")
-        }),
-        "{:?}",
-        config.startup_warnings
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn feature_requirements_warn_and_ignore_unknown_feature() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(
-                r#"
-[features]
-made_up_feature = true
-"#,
-            ),
-        )
-        .build()
-        .await?;
-
-    assert!(
-        config
-            .startup_warnings
-            .iter()
-            .any(|warning| warning
-                .contains("Ignoring unknown `features` requirement `made_up_feature`")),
-        "{:?}",
-        config.startup_warnings
-    );
-
-    Ok(())
-}
-
-#[tokio::test]
-async fn tool_suggest_discoverables_load_from_config_toml() -> std::io::Result<()> {
-    let cfg: ConfigToml = toml::from_str(
-        r#"
-[tool_suggest]
-discoverables = [
-  { type = "connector", id = "connector_alpha" },
-  { type = "plugin", id = "plugin_alpha@openai-curated" },
-  { type = "connector", id = "   " }
-]
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-
-    assert_eq!(
-        cfg.tool_suggest,
-        Some(ToolSuggestConfig {
-            discoverables: vec![
-                ToolSuggestDiscoverable {
-                    kind: ToolSuggestDiscoverableType::Connector,
-                    id: "connector_alpha".to_string(),
-                },
-                ToolSuggestDiscoverable {
-                    kind: ToolSuggestDiscoverableType::Plugin,
-                    id: "plugin_alpha@openai-curated".to_string(),
-                },
-                ToolSuggestDiscoverable {
-                    kind: ToolSuggestDiscoverableType::Connector,
-                    id: "   ".to_string(),
-                },
-            ],
-            disabled_tools: Vec::new(),
-        })
-    );
-
-    let codex_home = TempDir::new()?;
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.tool_suggest,
-        ToolSuggestConfig {
-            discoverables: vec![
-                ToolSuggestDiscoverable {
-                    kind: ToolSuggestDiscoverableType::Connector,
-                    id: "connector_alpha".to_string(),
-                },
-                ToolSuggestDiscoverable {
-                    kind: ToolSuggestDiscoverableType::Plugin,
-                    id: "plugin_alpha@openai-curated".to_string(),
-                },
-            ],
-            disabled_tools: Vec::new(),
-        }
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn tool_suggest_disabled_tools_load_from_config_toml() -> std::io::Result<()> {
-    let cfg: ConfigToml = toml::from_str(
-        r#"
-[tool_suggest]
-disabled_tools = [
-  { type = "connector", id = " connector_calendar " },
-  { type = "connector", id = "connector_calendar" },
-  { type = "connector", id = "   " },
-  { type = "plugin", id = "slack@openai-curated" }
-]
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-
-    assert_eq!(
-        cfg.tool_suggest,
-        Some(ToolSuggestConfig {
-            discoverables: Vec::new(),
-            disabled_tools: vec![
-                ToolSuggestDisabledTool::connector(" connector_calendar "),
-                ToolSuggestDisabledTool::connector("connector_calendar"),
-                ToolSuggestDisabledTool::connector("   "),
-                ToolSuggestDisabledTool::plugin("slack@openai-curated"),
-            ],
-        })
-    );
-
-    let codex_home = TempDir::new()?;
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.tool_suggest,
-        ToolSuggestConfig {
-            discoverables: Vec::new(),
-            disabled_tools: vec![
-                ToolSuggestDisabledTool::connector("connector_calendar"),
-                ToolSuggestDisabledTool::plugin("slack@openai-curated"),
-            ],
-        }
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn tool_suggest_disabled_tools_merge_across_config_layers() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let workspace = TempDir::new()?;
-    let workspace_key = workspace.path().to_string_lossy().replace('\\', "\\\\");
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        format!(
-            r#"
-[projects."{workspace_key}"]
-trust_level = "trusted"
-
-[tool_suggest]
-disabled_tools = [
-  {{ type = "connector", id = " user_connector " }},
-  {{ type = "plugin", id = "shared_plugin" }},
-  {{ type = "connector", id = "project_connector" }},
-]
-"#
-        ),
-    )?;
-
-    let project_config_dir = workspace.path().join(".codex");
-    std::fs::create_dir_all(&project_config_dir)?;
-    std::fs::write(
-        project_config_dir.join(CONFIG_TOML_FILE),
-        r#"
-[tool_suggest]
-disabled_tools = [
-  { type = "connector", id = "project_connector" },
-  { type = "plugin", id = "project_plugin" },
-  { type = "plugin", id = "shared_plugin" },
-]
-"#,
-    )?;
-
-    let config = ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .harness_overrides(ConfigOverrides {
-            cwd: Some(workspace.path().to_path_buf()),
-            ..Default::default()
-        })
-        .build()
-        .await?;
-
-    assert_eq!(
-        config.tool_suggest.disabled_tools,
-        vec![
-            ToolSuggestDisabledTool::connector("user_connector"),
-            ToolSuggestDisabledTool::plugin("shared_plugin"),
-            ToolSuggestDisabledTool::connector("project_connector"),
-            ToolSuggestDisabledTool::plugin("project_plugin"),
-        ]
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn experimental_realtime_start_instructions_load_from_config_toml() -> std::io::Result<()> {
-    let cfg: ConfigToml = toml::from_str(
-        r#"
-experimental_realtime_start_instructions = "start instructions from config"
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-
-    assert_eq!(
-        cfg.experimental_realtime_start_instructions.as_deref(),
-        Some("start instructions from config")
-    );
-
-    let codex_home = TempDir::new()?;
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.experimental_realtime_start_instructions.as_deref(),
-        Some("start instructions from config")
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn experimental_realtime_ws_base_url_loads_from_config_toml() -> std::io::Result<()> {
-    let cfg: ConfigToml = toml::from_str(
-        r#"experimental_realtime_ws_base_url = "http://127.0.0.1:8011"
-experimental_realtime_webrtc_call_base_url = "http://127.0.0.1:8082/v1"
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-
-    assert_eq!(
-        cfg.experimental_realtime_ws_base_url.as_deref(),
-        Some("http://127.0.0.1:8011")
-    );
-    assert_eq!(
-        cfg.experimental_realtime_webrtc_call_base_url.as_deref(),
-        Some("http://127.0.0.1:8082/v1")
-    );
-    let codex_home = TempDir::new()?;
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.experimental_realtime_ws_base_url.as_deref(),
-        Some("http://127.0.0.1:8011")
-    );
-    assert_eq!(
-        config.experimental_realtime_webrtc_call_base_url.as_deref(),
-        Some("http://127.0.0.1:8082/v1")
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn experimental_realtime_ws_backend_prompt_loads_from_config_toml() -> std::io::Result<()> {
-    let cfg: ConfigToml = toml::from_str(
-        r#"
-experimental_realtime_ws_backend_prompt = "prompt from config"
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-
-    assert_eq!(
-        cfg.experimental_realtime_ws_backend_prompt.as_deref(),
-        Some("prompt from config")
-    );
-
-    let codex_home = TempDir::new()?;
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.experimental_realtime_ws_backend_prompt.as_deref(),
-        Some("prompt from config")
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn experimental_realtime_ws_startup_context_loads_from_config_toml() -> std::io::Result<()> {
-    let cfg: ConfigToml = toml::from_str(
-        r#"
-experimental_realtime_ws_startup_context = "startup context from config"
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-
-    assert_eq!(
-        cfg.experimental_realtime_ws_startup_context.as_deref(),
-        Some("startup context from config")
-    );
-
-    let codex_home = TempDir::new()?;
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.experimental_realtime_ws_startup_context.as_deref(),
-        Some("startup context from config")
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn experimental_realtime_ws_model_loads_from_config_toml() -> std::io::Result<()> {
-    let cfg: ConfigToml = toml::from_str(
-        r#"
-experimental_realtime_ws_model = "realtime-test-model"
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-
-    assert_eq!(
-        cfg.experimental_realtime_ws_model.as_deref(),
-        Some("realtime-test-model")
-    );
-
-    let codex_home = TempDir::new()?;
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.experimental_realtime_ws_model.as_deref(),
-        Some("realtime-test-model")
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn realtime_config_with_legacy_voice_uses_realtime_defaults() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        "[realtime]\nvoice = \"marin\"",
-    )?;
-    let config = ConfigBuilder::default()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .loader_overrides(LoaderOverrides::without_managed_config_for_tests())
-        .strict_config(/*strict_config*/ true)
-        .build()
-        .await?;
-
-    assert_eq!(config.realtime, RealtimeConfig::default());
-    Ok(())
-}
-
-#[tokio::test]
-async fn realtime_loads_from_config_toml() -> std::io::Result<()> {
-    let cfg: ConfigToml = toml::from_str(
-        r#"
-[realtime]
-version = "v2"
-type = "transcription"
-transport = "webrtc"
-"#,
-    )
-    .expect("TOML deserialization should succeed");
-
-    assert_eq!(
-        cfg.realtime,
-        Some(RealtimeToml {
-            version: Some(RealtimeWsVersion::V2),
-            session_type: Some(RealtimeWsMode::Transcription),
-            transport: Some(RealtimeTransport::WebRtc),
-            ..RealtimeToml::default()
-        })
-    );
-
-    let codex_home = TempDir::new()?;
-    let config = Config::load_from_base_config_with_overrides(
-        cfg,
-        ConfigOverrides::default(),
-        codex_home.abs(),
-    )
-    .await?;
-
-    assert_eq!(
-        config.realtime,
-        RealtimeConfig {
-            version: RealtimeWsVersion::V2,
-            session_type: RealtimeWsMode::Transcription,
-            transport: RealtimeTransport::WebRtc,
-        }
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn realtime_audio_loads_from_config_toml() -> std::io::Result<()> {
-    for selection in ["1", "[1, 2]"] {
-        let cfg: ConfigToml = toml::from_str(&format!(
-            "[audio]\nmicrophone = \"USB Mic\"\nmicrophone_channel = {selection}\nspeaker = \"Desk Speakers\"\n"
-        )).expect("TOML deserialization should succeed");
-        let expected_audio = cfg.audio.as_ref().unwrap().clone();
-        let codex_home = TempDir::new()?;
-        let config = Config::load_from_base_config_with_overrides(
-            cfg,
-            ConfigOverrides::default(),
-            codex_home.abs(),
-        )
-        .await?;
-        assert_eq!(
-            config.realtime_audio,
-            codex_config::config_toml::RealtimeAudioConfig {
-                microphone: Some("USB Mic".into()),
-                speaker: Some("Desk Speakers".into()),
-                microphone_channel: expected_audio.microphone_channel,
-            }
-        );
-    }
-    for invalid in ["0", "[1, 0]"] {
-        assert!(
-            toml::from_str::<ConfigToml>(&format!("[audio]\nmicrophone_channel = {invalid}"))
-                .is_err()
-        );
-    }
-    Ok(())
-}
-
-#[derive(Deserialize, Debug, PartialEq)]
-struct TuiTomlTest {
-    #[serde(default, flatten)]
-    notifications: TuiNotificationSettings,
-}
-
-#[derive(Deserialize, Debug, PartialEq)]
-struct RootTomlTest {
-    tui: TuiTomlTest,
-}
-
-#[test]
-fn test_tui_notifications_true() {
-    let toml = r#"
-            [tui]
-            notifications = true
-        "#;
-    let parsed: RootTomlTest = toml::from_str(toml).expect("deserialize notifications=true");
-    assert_matches!(
-        parsed.tui.notifications.notifications,
-        Notifications::Enabled(true)
-    );
-}
-
-#[test]
-fn test_tui_notifications_custom_array() {
-    let toml = r#"
-            [tui]
-            notifications = ["foo"]
-        "#;
-    let parsed: RootTomlTest = toml::from_str(toml).expect("deserialize notifications=[\"foo\"]");
-    assert_matches!(
-        parsed.tui.notifications.notifications,
-        Notifications::Custom(ref v) if v == &vec!["foo".to_string()]
-    );
-}
-
-#[test]
-fn test_tui_notification_method() {
-    let toml = r#"
-            [tui]
-            notification_method = "bel"
-        "#;
-    let parsed: RootTomlTest =
-        toml::from_str(toml).expect("deserialize notification_method=\"bel\"");
-    assert_eq!(parsed.tui.notifications.method, NotificationMethod::Bel);
-}
-
-#[test]
-fn test_tui_notification_condition_defaults_to_unfocused() {
-    let toml = r#"
-            [tui]
-        "#;
-    let parsed: RootTomlTest =
-        toml::from_str(toml).expect("deserialize default notification condition");
-    assert_eq!(
-        parsed.tui.notifications.condition,
-        NotificationCondition::Unfocused
-    );
-}
-
-#[test]
-fn test_tui_notification_condition_always() {
-    let toml = r#"
-            [tui]
-            notification_condition = "always"
-        "#;
-    let parsed: RootTomlTest =
-        toml::from_str(toml).expect("deserialize notification_condition=\"always\"");
-    assert_eq!(
-        parsed.tui.notifications.condition,
-        NotificationCondition::Always
-    );
-}
-
-#[test]
-fn test_tui_notification_condition_rejects_unknown_value() {
-    let toml = r#"
-            [tui]
-            notification_condition = "background"
-        "#;
-    let err = toml::from_str::<RootTomlTest>(toml).expect_err("reject unknown condition");
-    let err = err.to_string();
-    assert!(
-        err.contains("unknown variant `background`")
-            && err.contains("unfocused")
-            && err.contains("always"),
-        "unexpected error: {err}"
-    );
-}
-
-async fn load_with_enterprise_requirement(
-    codex_home: &TempDir,
-    requirements: impl Into<String>,
-) -> std::io::Result<Config> {
-    ConfigBuilder::without_managed_config_for_tests()
-        .codex_home(codex_home.path().to_path_buf())
-        .fallback_cwd(Some(codex_home.path().to_path_buf()))
-        .cloud_config_bundle(
-            CloudConfigBundleFixture::loader_with_enterprise_requirement(requirements),
-        )
-        .build()
-        .await
-}
-
-#[test_case::test_case(true; "enforce_sqlite_journal_mode")]
-#[test_case::test_case(false; "preserve_sqlite_journal_mode")]
-#[tokio::test]
-async fn exact_requirements_apply_to_runtime_config(
-    enforce_delete_on_nfs: bool,
-) -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let unused_diagnostics = codex_home.path().join("unused-diagnostics");
-    std::fs::write(&unused_diagnostics, "not a directory")?;
-    let catalog_path = codex_home.path().join("required-models.json");
-    let mut catalog = bundled_models_response()
-        .unwrap_or_else(|err| panic!("bundled models.json should parse: {err}"));
-    catalog.models = catalog.models.into_iter().take(1).collect();
-    std::fs::write(
-        &catalog_path,
-        serde_json::to_string(&catalog).expect("serialize catalog"),
-    )?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        format!(
-            r#"
-log_dir = {unused_diagnostics:?}
-check_for_update_on_startup = true
-allow_login_shell = true
-unsafe_enforce_sqlite_journal_mode = false
-
-[feedback]
-enabled = true
-"#
-        ),
-    )?;
-
-    let required_sqlite_home = codex_home.path().join("required-state");
-    let required_log_dir = codex_home.path().join("required-logs");
-    let requirements = format!(
-        r#"
-sqlite_home = {:?}
-unsafe_enforce_sqlite_journal_mode = {enforce_delete_on_nfs}
-log_dir = {:?}
-model_catalog_json = {:?}
-check_for_update_on_startup = false
-allow_login_shell = false
-
-[feedback]
-enabled = false
-"#,
-        required_sqlite_home.display(),
-        required_log_dir.display(),
-        catalog_path.display(),
-    );
-    let config = load_with_enterprise_requirement(&codex_home, requirements).await?;
-
-    assert_eq!(
-        config.sqlite,
-        codex_state::SqliteConfig::new_for_testing(AbsolutePathBuf::try_from(
-            required_sqlite_home.clone()
-        )?)
-        .enable_delete_mode_on_nfs(enforce_delete_on_nfs)
-    );
-    assert_eq!(config.log_dir, required_log_dir);
-    assert_eq!(
-        (
-            config.sqlite.logs_db_path().parent(),
-            config.configured_log_dir(),
-        ),
-        (
-            Some(required_sqlite_home.as_path()),
-            Some(required_log_dir.as_path())
-        ),
-    );
-    assert_eq!(config.model_catalog, Some(catalog));
-    assert!(!config.check_for_update_on_startup);
-    assert!(!config.permissions.allow_login_shell);
-    assert!(!config.feedback_enabled);
-    assert!(config.startup_warnings.iter().any(|warning| {
-        warning.contains("Configured value for `check_for_update_on_startup` is overridden")
-    }));
-    Ok(())
-}
-
-#[test_case::test_case(
-    r#"
-[otel]
-tool_result = { max_bytes = 4096 }
-log_user_prompt = true
-environment = "user"
-exporter = { otlp-http = { endpoint = "https://user.example/logs", protocol = "json", headers = { Authorization = "user-secret" } } }
-trace_exporter = { otlp-grpc = { endpoint = "https://user.example:4317" } }
-metrics_exporter = "statsig"
-span_attributes = { "deployment.environment" = "user", machine = "laptop" }
-tracestate = { vendor = { tenant = "user", region = "us" }, other = { keep = "yes" } }
-"#,
-    r#"
-[otel]
-tool_result = { max_bytes = 1024 }
-log_user_prompt = false
-environment = "production"
-exporter = { otlp-http = { endpoint = "https://managed.example/logs", protocol = "binary", headers = { Authorization = "managed-secret" } } }
-trace_exporter = "none"
-metrics_exporter = { otlp-grpc = { endpoint = "https://managed.example:4317" } }
-span_attributes = { "deployment.environment" = "production", team = "platform" }
-tracestate = { vendor = { tenant = "managed" }, managed = { required = "yes" } }
-"#,
-    r#"
-[otel]
-tool_result = { max_bytes = 1024 }
-log_user_prompt = false
-environment = "production"
-exporter = { otlp-http = { endpoint = "https://managed.example/logs", protocol = "binary", headers = { Authorization = "managed-secret" } } }
-trace_exporter = "none"
-metrics_exporter = { otlp-grpc = { endpoint = "https://managed.example:4317" } }
-span_attributes = { "deployment.environment" = "production", machine = "laptop", team = "platform" }
-tracestate = { vendor = { tenant = "managed", region = "us" }, other = { keep = "yes" }, managed = { required = "yes" } }
-"#,
-    true; "managed_exact_values_and_unmanaged_metadata"
-)]
-#[test_case::test_case(
-    "[otel]\nenvironment = 'user'", "[otel]\ntool_result = { max_bytes = 1024 }",
-    "[otel]\nenvironment = 'user'\ntool_result = { max_bytes = 1024 }", false; "unset_user_limit"
-)]
-#[test_case::test_case(
-    "[otel]\ntool_result = { max_bytes = 2048 }", "[otel]\ntool_result = { max_bytes = 1024 }",
-    "[otel]\ntool_result = { max_bytes = 1024 }", true; "explicit_default_user_limit"
-)]
-#[test_case::test_case(
-    "", "[otel]\ntool_result = {}", "[otel]\ntool_result = { max_bytes = 2048 }", false; "managed_default_limit"
-)]
-#[test_case::test_case(
-    "", "[otel]\ntool_result = { max_bytes = 0 }", "[otel]\ntool_result = { max_bytes = 0 }", false; "managed_zero_limit"
-)]
-#[test_case::test_case(
-    "[otel]\nlog_agent_responses = false\nlog_guardian_assessments = true",
-    "[otel]\nlog_agent_responses = true\nlog_guardian_assessments = false",
-    "[otel]\nlog_agent_responses = true\nlog_guardian_assessments = false", true; "managed_logging_flags"
-)]
-#[test_case::test_case(
-    "[otel]\nlog_sse_deltas = true", "[otel]\nlog_sse_deltas = false",
-    "[otel]\nlog_sse_deltas = false", true; "managed_sse_delta_logs"
-)]
-#[tokio::test]
-async fn otel_requirements_resolve_config(
-    user_config: &str,
-    requirements: &str,
-    expected_config: &str,
-    expect_override_warning: bool,
-) -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(codex_home.path().join(CONFIG_TOML_FILE), user_config)?;
-    let config = load_with_enterprise_requirement(&codex_home, requirements).await?;
-    let expected: ConfigToml =
-        toml::from_str(expected_config).expect("expected OTEL config should deserialize");
-    let mut warnings = Vec::new();
-    assert_eq!(
-        config.otel,
-        super::otel::resolve_config(expected.otel.unwrap_or_default(), &mut warnings)
-    );
-    assert_eq!(
-        config
-            .startup_warnings
-            .iter()
-            .find(|warning| warning.contains("Configured values under `otel` are overridden"))
-            .map(String::as_str),
-        expect_override_warning.then_some(
-            "Configured values under `otel` are overridden by requirements from enterprise-managed requirements Base requirements (req_1).",
-        ),
-    );
-    assert!(
-        config
-            .startup_warnings
-            .iter()
-            .all(|warning| !warning.contains("managed-secret"))
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn analytics_disabled_preserves_managed_metrics_exporter() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    std::fs::write(
-        codex_home.path().join(CONFIG_TOML_FILE),
-        r#"
-[analytics]
-enabled = false
-"#,
-    )?;
-
-    let config = load_with_enterprise_requirement(
-        &codex_home,
-        r#"
-[otel]
-metrics_exporter = { otlp-http = { endpoint = "http://127.0.0.1:1/v1/metrics", protocol = "json" } }
-"#,
-    )
-    .await?;
-
-    assert!(matches!(
-        config.otel.metrics_exporter,
-        OtelExporterKind::OtlpHttp { .. }
-    ));
-    assert!(
-        crate::otel_init::build_provider(
-            &config,
-            env!("CARGO_PKG_VERSION"),
-            /*service_name_override*/ None,
-            /*default_analytics_enabled*/ true,
-        )
-        .expect("managed metrics configuration should remain valid")
-        .is_some(),
-        "analytics.enabled=false should preserve the custom managed metrics exporter"
-    );
-    Ok(())
-}
-
-#[tokio::test]
-async fn absent_allow_login_shell_does_not_report_an_override() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let config = load_with_enterprise_requirement(&codex_home, "allow_login_shell = false").await?;
-
-    assert!(!config.permissions.allow_login_shell);
-    assert!(
-        config
-            .startup_warnings
-            .iter()
-            .all(|warning| !warning.contains("allow_login_shell"))
-    );
-    Ok(())
-}
-
-#[test]
-fn sqlite_home_env_conflict_reports_an_override() -> std::io::Result<()> {
-    let codex_home = TempDir::new()?;
-    let required = AbsolutePathBuf::try_from(codex_home.path().join("required-state"))?;
-    let environment = codex_home.path().join("environment-state");
-    let requirement = Sourced::new(required.clone(), RequirementSource::Unknown);
-    let mut warnings = Vec::new();
-
-    super::requirements::push_sqlite_home_env_override_warning(
-        /*configured_sqlite_home*/ None,
-        Some(environment.as_path()),
-        Some(&requirement),
-        &mut warnings,
-    );
-    assert_eq!(
-        warnings,
-        vec![format!(
-            "Environment value for `$CODEX_SQLITE_HOME` is overridden by the required `sqlite_home` value {required:?} from {}.",
-            RequirementSource::Unknown
-        )]
-    );
-
-    warnings.clear();
-    super::requirements::push_sqlite_home_env_override_warning(
-        /*configured_sqlite_home*/ None,
-        Some(required.as_path()),
-        Some(&requirement),
-        &mut warnings,
-    );
-    assert!(warnings.is_empty());
-
-    super::requirements::push_sqlite_home_env_override_warning(
-        Some(&required),
-        Some(environment.as_path()),
-        Some(&requirement),
-        &mut warnings,
-    );
-    assert!(warnings.is_empty());
-
-    Ok(())
-}
```

### codex-rs/core/src/config/mod.rs — top-level-reviewer-default

```diff
--- rust-v0.174.0/codex-rs/core/src/config/mod.rs
+++ rust-v0.175.0/codex-rs/core/src/config/mod.rs
@@ -4677,6 +4658,20 @@
             // permissions after requirements forced a fallback.
             active_permission_profile = None;
             profile_workspace_roots.clear();
+        }
+        let requested_approvals_reviewer = approvals_reviewer_override.or(cfg.approvals_reviewer);
+        if let Some(reviewer) = requested_approvals_reviewer {
+            apply_requirement_constrained_value(
+                "approvals_reviewer",
+                reviewer,
+                &mut constrained_approvals_reviewer,
+                &mut startup_warnings,
+            )?;
+        } else if let Err(err) = constrained_approvals_reviewer.set(ApprovalsReviewer::User) {
+            tracing::warn!(
+                error = %err,
+                "default approvals reviewer is disallowed by requirements; falling back to required default"
+            );
         }
         apply_requirement_constrained_value(
             "web_search_mode",
```

### codex-rs/core/src/hook_runtime.rs — hook-command-cwd

```diff
--- rust-v0.174.0/codex-rs/core/src/hook_runtime.rs
+++ rust-v0.175.0/codex-rs/core/src/hook_runtime.rs
@@ -210,36 +218,49 @@
 /// `tool_name` is the canonical name serialized to hook stdin. Matcher aliases
 /// are internal compatibility names used only for selecting configured hook
 /// handlers.
+#[allow(clippy::too_many_arguments)]
 pub(crate) async fn run_pre_tool_use_hooks(
     sess: &Arc<Session>,
     step_context: &StepContext,
-    tool_use_id: String,
-    tool_name: &HookToolName,
-    tool_input: &Value,
+    tool_use_id: &str,
+    parent_tool_use_id: Option<&str>,
+    payload: &PreToolUsePayload,
     tool_cwd: Option<codex_utils_path_uri::PathUri>,
     target_environments: &[&str],
+    context_policy: PreToolUseContextPolicy,
 ) -> PreToolUseHookResult {
+    let PreToolUsePayload {
+        tool_name,
+        tool_input,
+    } = payload;
     let turn_context = &step_context.turn;
+    let is_patch = tool_name == &HookToolName::apply_patch();
+    let hooks = with_tool_environment_hooks(
+        sess,
+        turn_context,
+        &step_context.environments,
+        target_environments,
+        tool_cwd.as_ref().filter(|_| is_patch),
+    );
+    let tool_target_is_remote =
+        tool_target_is_remote(&step_context.environments, target_environments, is_patch);
     let request = PreToolUseRequest {
         session_id: sess.session_id().into(),
         turn_id: turn_context.sub_id.clone(),
         subagent: thread_spawn_subagent_hook_context(sess, turn_context),
         cwd: tool_hook_cwd(&step_context.environments, turn_context),
-        tool_cwd,
+        tool_cwd: tool_cwd.filter(|_| tool_target_is_remote != Some(true)),
+        tool_target_is_remote,
         transcript_path: sess.hook_transcript_path().await,
         model: step_context.settings.model_info.slug.clone(),
         permission_mode: hook_permission_mode(step_context.settings.approval_policy()),
         tool_name: tool_name.name().to_string(),
         matcher_aliases: tool_name.matcher_aliases().to_vec(),
-        tool_use_id,
+        tool_use_id: tool_use_id.to_owned(),
+        parent_tool_use_id: parent_tool_use_id.map(str::to_owned),
         tool_input: tool_input.clone(),
+        review_only: context_policy == PreToolUseContextPolicy::RecordedReview,
     };
-    let hooks = with_tool_environment_hooks(
-        sess,
-        turn_context,
-        &step_context.environments,
-        target_environments,
-    );
     let preview_runs = hooks.preview_pre_tool_use(&request);
     emit_hook_started_events(sess, turn_context, preview_runs).await;
```

### codex-rs/core/src/mcp_tool_call.rs — apps-server-approval, permission-hook-tools, tool-approval-caller-0-172

```diff
--- rust-v0.174.0/codex-rs/core/src/mcp_tool_call.rs
+++ rust-v0.175.0/codex-rs/core/src/mcp_tool_call.rs
@@ -1651,7 +1763,7 @@
     permission_source: McpPermissionSource<'_>,
     environment_id: &str,
     server_key: &McpServerKey,
-    policy: McpToolApprovalPolicy,
+    policy: &McpToolApprovalPolicy,
     requested_reviewer: ApprovalsReviewer,
 ) -> McpToolApprovalRequirement {
     let turn_context = &step_context.turn;
@@ -1791,10 +1915,28 @@
         retry_reason: None,
         network_approval_context: None,
     };
+    // The user prompt is polled only after PermissionRequest hooks and reviewer policy.
+    let mut restored = false;
+    let user_prompt = async {
+        if let Some(key) = grant.as_deref()
+            && let Some(store) = policy.conversation_store.as_ref()
+            && store.contains(sess.thread_id(), key)
+        {
+            restored = true;
+            return ApprovalResolution::user(ReviewDecision::Approved);
+        }
+        request_mcp_tool_user_approval(sess, &step_context.turn, call_id, &action, grant.is_some())
+            .await
+    };
     let approval = sess
-        .request_approval(action, approval_context, /*command_approval*/ None)
+        .request_approval_with_user_prompt(&action, &approval_context, user_prompt)
         .await;
     Some(McpToolApproval {
+        grant: grant.filter(|_| {
+            restored
+                || (matches!(approval.result, Ok(ReviewDecision::ApprovedForSession))
+                    && approval.source == Some(ApprovalResolutionSource::User))
+        }),
         decision: match approval.result {
             Ok(decision) => decision,
             Err(ToolError::Rejected(rejection)) => ReviewDecision::denied(rejection),
@@ -2082,6 +2230,7 @@
 }
 
 fn mcp_tool_approval_policy(
+    sess: &Session,
     call: &PreparedMcpCall,
     metadata: &McpToolApprovalMetadata,
 ) -> Option<McpToolApprovalPolicy> {
```

### codex-rs/hooks/src/engine/discovery.rs — hooks

```diff
--- rust-v0.174.0/codex-rs/hooks/src/engine/discovery.rs
+++ rust-v0.175.0/codex-rs/hooks/src/engine/discovery.rs
@@ -526,6 +526,7 @@
     let source = crate::EnvironmentHookSource {
         environment_id: environment_id.to_owned(),
         cwd: cwd.clone(),
+        tool_cwd: None,
         hooks: hooks.clone(),
     };
     let discovered = discover_environment_hooks(vec![source], /*display_order*/ 0);
@@ -592,6 +593,7 @@
         handler.source_path = super::HandlerSourcePath::Environment {
             environment_id: source.environment_id.clone(),
             cwd: source.cwd.clone(),
+            tool_cwd: source.tool_cwd.clone(),
             source_path: path.clone().into(),
         };
     }
```

### codex-rs/otel/src/provider.rs — otel-helper-start

```diff
--- rust-v0.174.0/codex-rs/otel/src/provider.rs
+++ rust-v0.175.0/codex-rs/otel/src/provider.rs
@@ -211,6 +212,16 @@
         Self::try_new_with_exporters::<AllExporters>(settings)
     }
 
+    /// Apply the process owner's settings. A disabled configuration discards buffered startup
+    /// operations. Constructing a secondary provider with `try_new` leaves that decision to its host.
+    pub fn try_new_for_process(settings: &OtelSettings) -> Result<Option<Self>, Box<dyn Error>> {
+        let provider = Self::try_new(settings)?;
+        if provider.as_ref().and_then(Self::metrics).is_none() {
+            crate::metrics::buffered::GLOBAL.disable(/*owner*/ None);
+        }
+        Ok(provider)
+    }
+
     /// Builds a provider for traces over OTLP/HTTP.
     /// Returns an error if any other signal or transport is configured.
     pub fn try_new_http_traces(settings: &OtelSettings) -> Result<Option<Self>, Box<dyn Error>> {
@@ -247,7 +258,6 @@
             // Tracestate propagation is process-global; clear it when these
             // settings do not install an active provider.
             crate::trace_context::set_tracestate_entries(BTreeMap::new())?;
-            crate::metrics::buffered::GLOBAL.disable();
             install_global_tracer_provider(/*tracer_provider*/ None);
             debug!("No OTEL exporter enabled in settings.");
             return Ok(None);
```

### codex-rs/protocol/src/config_types.rs — top-level-reviewer-values

```diff
--- rust-v0.174.0/codex-rs/protocol/src/config_types.rs
+++ rust-v0.175.0/codex-rs/protocol/src/config_types.rs
@@ -189,9 +189,10 @@
 #[ts(type = r#""user" | "auto_review" | "guardian_subagent""#)]
 /// Configures who approval requests are routed to for review. Examples
 /// include sandbox escapes, blocked network access, MCP approval prompts, and
-/// ARC escalations. Defaults to `user`. `auto_review` uses a carefully
-/// prompted subagent to gather relevant context and apply a risk-based
-/// decision framework before approving or denying the request.
+/// ARC escalations. Eligible OpenAI sessions default to `auto_review`. `user`
+/// requests manual review. `auto_review` uses a carefully prompted subagent
+/// to gather relevant context and apply a risk-based decision framework before
+/// approving or denying the request.
 pub enum ApprovalsReviewer {
     #[default]
     #[serde(rename = "user")]
```

### codex-rs/protocol/src/permissions_tests.rs — project-settings-write

```diff
--- rust-v0.174.0/codex-rs/protocol/src/permissions_tests.rs
+++ rust-v0.175.0/codex-rs/protocol/src/permissions_tests.rs
@@ -832,16 +833,28 @@
     let dot_codex_config = cwd.path().join(".codex").join("config.toml");
     let dot_aws_config = cwd.path().join(".aws").join("config");
     let root = AbsolutePathBuf::from_absolute_path(cwd.path()).expect("absolute cwd");
+    let context = LocalPolicyContext::new(cwd.path()).expect("local policy context");
     let file_system_policy = FileSystemSandboxPolicy::restricted(vec![FileSystemSandboxEntry {
         path: root.into(),
         access: FileSystemAccessMode::Write,
         missing_path_behavior: None,
     }]);
 
-    assert!(!file_system_policy.can_write_local_path_with_cwd(&dot_git_config, cwd.path()));
-    assert!(!file_system_policy.can_write_local_path_with_cwd(&dot_agents_config, cwd.path()));
-    assert!(!file_system_policy.can_write_local_path_with_cwd(&dot_codex_config, cwd.path()));
-    assert!(!file_system_policy.can_write_local_path_with_cwd(&dot_aws_config, cwd.path()));
+    let matching = file_system_policy
+        .prepare_local_matching(&context.as_context())
+        .expect("prepare local permissions");
+    let results = [
+        dot_git_config.as_path(),
+        dot_agents_config.as_path(),
+        dot_codex_config.as_path(),
+        dot_aws_config.as_path(),
+        cwd.path().join("ordinary.txt").as_path(),
+    ]
+    .map(|path| {
+        let path = PathUri::from_host_native_path(path).expect("native path");
+        matching.can_write_path(&path).expect("match permissions")
+    });
+    assert_eq!(results, [false, false, false, false, true]);
 
     let writable_roots = file_system_policy.get_writable_roots_with_cwd(cwd.path());
     assert_eq!(writable_roots.len(), 1);
```

### codex-rs/protocol/src/protocol.rs — approval, sandbox

```diff
--- rust-v0.174.0/codex-rs/protocol/src/protocol.rs
+++ rust-v0.175.0/codex-rs/protocol/src/protocol.rs
@@ -250,6 +250,10 @@
     pub start_before: Option<SystemTime>,
     /// Applies only to existing calls; external headers require an explicit host-selected URL.
     pub existing_call_auth: RealtimeExistingCallAuth,
+    /// Let host extensions attribute accepted handoffs to this existing media call.
+    /// Set only when the host selected a trusted endpoint that authenticates the
+    /// attachment to the exact call. Never opt in from public request parameters.
+    pub attest_realtime_origin: bool,
 }
 
 /// A caller-owned realtime sideband. Dropping either direction seals input and ends
@@ -703,8 +707,9 @@
     /// Interrupt a spawned agent, respecting its configured sampling boundary.
     InterruptAgent,
 
-    /// Interrupt the named turn only if no input is queued for it.
-    /// The decision is acknowledged before cancellation finishes.
+    /// Interrupt the named turn only if no input is queued for it. This emits `TurnAborted`
+    /// without adding a synthetic `<turn_aborted>` message to the next model request. The
+    /// decision is acknowledged before cancellation finishes.
     #[debug("InterruptIfNoPendingInput {{ turn_id: {turn_id:?} }}")]
     InterruptIfNoPendingInput {
         turn_id: String,
@@ -2201,12 +2206,26 @@
     TurnAborted(TurnAbortedEvent),
 }
 
+/// Identifies the owner and model of a Guardian response in its parent's rollout.
+#[derive(Debug, Clone, Deserialize, Serialize, TS, JsonSchema, PartialEq, Eq)]
+pub struct GuardianResponseAttribution {
+    pub parent_turn_id: String,
+    pub model: String,
+    /// Whether Core received an incomplete-response error with usage.
+    #[serde(default)]
+    pub incomplete_error: bool,
+}
+
 /// Exact usage and metadata reported by one upstream Responses API completion.
 ///
 /// Unlike TokenCountEvent, this is not accumulated, estimated, or replayed.
 #[derive(Debug, Clone, Deserialize, Serialize, TS, JsonSchema)]
 pub struct RawResponseCompletedEvent {
     pub response_id: String,
+    /// Rollout-only Guardian usage can come from completed or incomplete responses.
+    #[serde(default, skip_serializing_if = "Option::is_none")]
+    #[ts(optional)]
+    pub guardian: Option<GuardianResponseAttribution>,
     pub token_usage: Option<TokenUsage>,
     pub usage_metadata: Option<crate::ResponseUsageMetadata>,
 }
@@ -2768,8 +2787,19 @@
     pub balance: Option<String>,
 }
 
+#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Deserialize, Serialize, JsonSchema, TS)]
+#[serde(rename_all = "camelCase")]
+#[ts(export_to = "v2/", rename_all = "camelCase")]
+pub enum SpendControlUnit {
+    #[default]
+    Credit,
+    Usd,
+}
+
 #[derive(Debug, Clone, PartialEq, Deserialize, Serialize, JsonSchema, TS)]
 pub struct SpendControlLimitSnapshot {
+    #[serde(default)]
+    pub unit: SpendControlUnit,
     pub limit: String,
     pub used: String,
     pub remaining_percent: i32,
```

### Configuration fields

[Schema at this release](https://github.com/openai/codex/blob/e238de1bcd1053af0d24da373a37391f5dd4df63/codex-rs/core/config.schema.json)

- Changed: `approvals_reviewer`
- Changed: `apps.*.approvals_reviewer`
- Changed: `apps.*.links.*.approvals_reviewer`
- Changed: `apps.*.tools.*.approvals_reviewer`
- Changed: `apps._default.approvals_reviewer`
- Changed: `features.guardianv2.async_classifier_conversation_token_limit`
- Added: `features.mcp_refresh_reason_telemetry`
- Changed: `features.multi_agent_v2.disable_direct_message`
- Added: `features.pets`
- Added: `features.pets_creation`
- Added: `model_providers.*.usage_url`
- Changed: `plugins.*.apps.*.approvals_reviewer`
- Changed: `plugins.*.apps.*.links.*.approvals_reviewer`
- Changed: `plugins.*.apps.*.tools.*.approvals_reviewer`
- Changed: `profiles.*.approvals_reviewer`
- Changed: `profiles.*.features.guardianv2.async_classifier_conversation_token_limit`
- Added: `profiles.*.features.mcp_refresh_reason_telemetry`
- Changed: `profiles.*.features.multi_agent_v2.disable_direct_message`
- Added: `profiles.*.features.pets`
- Added: `profiles.*.features.pets_creation`
- Added: `tui.max_conversation_width`

## rust-v0.175.0 → rust-v0.176.0

Commit: `131c5624e2f3e6f26b062c41594b1a53d8eb1981`

### codex-rs/config/src/types.rs — apps

```diff
--- rust-v0.175.0/codex-rs/config/src/types.rs
+++ rust-v0.176.0/codex-rs/config/src/types.rs
@@ -163,7 +163,7 @@
     Ephemeral,
 }
 
-/// Determine where Codex should store and read MCP credentials.
+/// Local MCP OAuth credential storage policy.
 #[derive(Debug, Default, Copy, Clone, PartialEq, Eq, Serialize, Deserialize, JsonSchema)]
 #[serde(rename_all = "lowercase")]
 pub enum OAuthCredentialsStoreMode {
@@ -178,6 +178,8 @@
     File,
     /// Keyring when available, otherwise fail.
     Keyring,
+    /// Skip local MCP OAuth credential storage and login. Use credentials supplied by the host.
+    Disabled,
 }
 
 /// Determine how auth credentials should use keyring-backed storage.
@@ -1262,12 +1264,14 @@
 ///
 /// This intentionally excludes transport settings: plugin manifests own how the
 /// MCP server is launched, while host config owns enablement, auth, and tool policy.
-#[derive(Serialize, Deserialize, Debug, Clone, PartialEq, Eq, JsonSchema)]
+#[derive(Serialize, Deserialize, Debug, Clone, PartialEq, Eq, Default, JsonSchema)]
 #[schemars(deny_unknown_fields)]
 pub struct PluginMcpServerConfig {
-    /// When `false`, Codex skips initializing this plugin MCP server.
-    #[serde(default = "default_enabled")]
-    pub enabled: bool,
+    /// For an enabled plugin, `true` turns on the server even if the plugin's
+    /// `.mcp.json` disables it. `false` turns it off. Omission preserves the
+    /// bundled value. Auth and tool restrictions still apply.
+    #[serde(default, skip_serializing_if = "Option::is_none")]
+    pub enabled: Option<bool>,
 
     /// Retired EMA overlays must disable the server instead of losing their auth policy.
     #[serde(
@@ -1294,19 +1298,6 @@
     /// Per-tool policy settings keyed by tool name.
     #[serde(default, skip_serializing_if = "HashMap::is_empty")]
     pub tools: HashMap<String, McpServerToolConfig>,
-}
-
-impl Default for PluginMcpServerConfig {
-    fn default() -> Self {
-        Self {
-            enabled: true,
-            has_unsupported_ema_auth: false,
-            default_tools_approval_mode: None,
-            enabled_tools: None,
-            disabled_tools: None,
-            tools: HashMap::new(),
-        }
-    }
 }
 
 fn unsupported_plugin_ema_auth<'de, D>(deserializer: D) -> Result<bool, D::Error>
```

### codex-rs/core/config.schema.json — schema

```diff
--- rust-v0.175.0/codex-rs/core/config.schema.json
+++ rust-v0.176.0/codex-rs/core/config.schema.json
@@ -949,6 +949,9 @@
             "code_mode_prewarm": {
               "type": "boolean"
             },
+            "code_mode_schema_composition": {
+              "type": "boolean"
+            },
             "code_mode_tool_description_first": {
               "type": "boolean"
             },
@@ -979,10 +982,16 @@
             "compaction_image_budget": {
               "type": "boolean"
             },
+            "compress_skill_paths": {
+              "type": "boolean"
+            },
             "computer_use": {
               "type": "boolean"
             },
             "concurrent_reasoning_summaries": {
+              "type": "boolean"
+            },
+            "config_tools": {
               "type": "boolean"
             },
             "connector_tool_result_passthrough": {
@@ -1019,6 +1028,15 @@
               "type": "boolean"
             },
             "default_mode_request_user_input": {
+              "type": "boolean"
+            },
+            "defer_async_user_messaging": {
+              "type": "boolean"
+            },
+            "defer_environment_context": {
+              "type": "boolean"
+            },
+            "defer_goal_tools": {
               "type": "boolean"
             },
             "defer_image_generation": {
@@ -1090,6 +1108,9 @@
             "guardian_approval": {
               "type": "boolean"
             },
+            "guardian_audio_transcription": {
+              "type": "boolean"
+            },
             "guardian_conversation_history_tools": {
               "type": "boolean"
             },
@@ -1137,6 +1158,9 @@
             },
             "guardianv3": {
               "$ref": "#/definitions/FeatureToml_for_GuardianV3ConfigToml"
+            },
+            "hide_model_catalog_in_context": {
+              "type": "boolean"
             },
             "hooks": {
               "type": "boolean"
@@ -1243,6 +1267,9 @@
             "model_catalog_in_context": {
               "type": "boolean"
             },
+            "model_catalog_lookup": {
+              "type": "boolean"
+            },
             "multi_agent": {
               "type": "boolean"
             },
@@ -1274,6 +1301,9 @@
               "type": "boolean"
             },
             "omit_skill_descriptions": {
+              "type": "boolean"
+            },
+            "omit_tool_namespace_descriptions": {
               "type": "boolean"
             },
             "output_token_replay": {
@@ -1490,6 +1520,9 @@
               "type": "boolean"
             },
             "tui_app_server": {
+              "type": "boolean"
+            },
+            "tui_dots": {
               "type": "boolean"
             },
             "tui_extensions_statusline": {
@@ -2447,7 +2480,7 @@
           "type": "number"
         },
         "sync_elastic_budgeting": {
-          "description": "Enable elastic allocation for synchronous Guardian requests. Defaults to false.",
+          "description": "Synchronous Guardian requests use the built-in elastic budget by default. Set false for fixed budgeting or true to use `sync_elastic_sections`.",
           "type": "boolean"
         },
         "sync_elastic_sections": {
@@ -3610,7 +3643,7 @@
           "type": "integer"
         },
         "disable_direct_message": {
-          "description": "Disable V2 direct-message tools while retaining automatic child results. V3 workers use `send_message` to report results, so V3 always includes it in the native tool set.",
+          "description": "Disable direct messages. V2 still delivers child results automatically. V3 workers need `post` to report results.",
           "type": "boolean"
         },
         "disable_native_tools": {
@@ -3618,6 +3651,10 @@
           "type": "boolean"
         },
         "enabled": {
+          "type": "boolean"
+        },
+        "expose_spawn_agent_environment_ids": {
+          "description": "Adds an optional `environment_ids` argument to `spawn_agent` so the parent can choose which of its execution environments the child inherits. Defaults to false.",
           "type": "boolean"
         },
         "expose_spawn_agent_model_overrides": {
@@ -4152,7 +4189,7 @@
       ]
     },
     "OAuthCredentialsStoreMode": {
-      "description": "Determine where Codex should store and read MCP credentials.",
+      "description": "Local MCP OAuth credential storage policy.",
       "oneOf": [
         {
           "description": "Prefer `Keyring` and use `File` when keyring storage is unavailable. Once an MCP client loads credentials from one store, that client keeps the resolved store for its lifetime so refreshes cannot switch to a possibly stale credential source. Credentials stored in the keyring will only be readable by Codex unless the user explicitly grants access via OS-level keyring access.",
@@ -4172,6 +4209,13 @@
           "description": "Keyring when available, otherwise fail.",
           "enum": [
             "keyring"
+          ],
+          "type": "string"
+        },
+        {
+          "description": "Skip local MCP OAuth credential storage and login. Use credentials supplied by the host.",
+          "enum": [
+            "disabled"
           ],
           "type": "string"
         }
@@ -4494,8 +4538,7 @@
           "type": "array"
         },
         "enabled": {
-          "default": true,
-          "description": "When `false`, Codex skips initializing this plugin MCP server.",
+          "description": "For an enabled plugin, `true` turns on the server even if the plugin's `.mcp.json` disables it. `false` turns it off. Omission preserves the bundled value. Auth and tool restrictions still apply.",
           "type": "boolean"
         },
         "enabled_tools": {
@@ -5719,6 +5762,8 @@
               "open_presets": null,
               "previous_permission_mode": null,
               "prompt_stack_back": null,
+              "scroll_down": null,
+              "scroll_up": null,
               "skip_question": null,
               "toggle_voice": null,
               "toggle_voice_mute": null
@@ -6346,6 +6391,22 @@
           ],
           "description": "Move back through pending async questions toward the composer."
         },
+        "scroll_down": {
+          "allOf": [
+            {
+              "$ref": "#/definitions/KeybindingsSpec"
+            }
+          ],
+          "description": "Scroll the fullscreen chat down by one row."
+        },
+        "scroll_up": {
+          "allOf": [
+            {
+              "$ref": "#/definitions/KeybindingsSpec"
+            }
+          ],
+          "description": "Scroll the fullscreen chat up by one row."
+        },
         "skip_question": {
           "allOf": [
             {
@@ -6954,6 +7015,8 @@
             "open_presets": null,
             "previous_permission_mode": null,
             "prompt_stack_back": null,
+            "scroll_down": null,
+            "scroll_up": null,
             "skip_question": null,
             "toggle_voice": null,
             "toggle_voice_mute": null
@@ -8448,6 +8511,9 @@
         "code_mode_prewarm": {
           "type": "boolean"
         },
+        "code_mode_schema_composition": {
+          "type": "boolean"
+        },
         "code_mode_tool_description_first": {
           "type": "boolean"
         },
@@ -8478,10 +8544,16 @@
         "compaction_image_budget": {
           "type": "boolean"
         },
+        "compress_skill_paths": {
+          "type": "boolean"
+        },
         "computer_use": {
           "type": "boolean"
         },
         "concurrent_reasoning_summaries": {
+          "type": "boolean"
+        },
+        "config_tools": {
           "type": "boolean"
         },
         "connector_tool_result_passthrough": {
@@ -8518,6 +8590,15 @@
           "type": "boolean"
         },
         "default_mode_request_user_input": {
+          "type": "boolean"
+        },
+        "defer_async_user_messaging": {
+          "type": "boolean"
+        },
+        "defer_environment_context": {
+          "type": "boolean"
+        },
+        "defer_goal_tools": {
           "type": "boolean"
         },
         "defer_image_generation": {
@@ -8589,6 +8670,9 @@
         "guardian_approval": {
           "type": "boolean"
         },
+        "guardian_audio_transcription": {
+          "type": "boolean"
+        },
         "guardian_conversation_history_tools": {
           "type": "boolean"
         },
@@ -8636,6 +8720,9 @@
         },
         "guardianv3": {
           "$ref": "#/definitions/FeatureToml_for_GuardianV3ConfigToml"
+        },
+        "hide_model_catalog_in_context": {
+          "type": "boolean"
         },
         "hooks": {
           "type": "boolean"
@@ -8742,6 +8829,9 @@
         "model_catalog_in_context": {
           "type": "boolean"
         },
+        "model_catalog_lookup": {
+          "type": "boolean"
+        },
         "multi_agent": {
           "type": "boolean"
         },
@@ -8773,6 +8863,9 @@
           "type": "boolean"
         },
         "omit_skill_descriptions": {
+          "type": "boolean"
+        },
+        "omit_tool_namespace_descriptions": {
           "type": "boolean"
         },
         "output_token_replay": {
@@ -8989,6 +9082,9 @@
           "type": "boolean"
         },
         "tui_app_server": {
+          "type": "boolean"
+        },
+        "tui_dots": {
           "type": "boolean"
         },
         "tui_extensions_statusline": {
@@ -9220,7 +9316,7 @@
         }
       ],
       "default": null,
-      "description": "Preferred backend for storing MCP OAuth credentials. keyring: Use an OS-specific keyring service. https://github.com/openai/codex/blob/main/codex-rs/rmcp-client/src/oauth.rs#L2 file: Use a file in the Codex home directory. auto (default): Use the OS-specific keyring service if available, otherwise use a file."
+      "description": "Local MCP OAuth credential storage policy. keyring: Use an OS-specific keyring service. https://github.com/openai/codex/blob/main/codex-rs/rmcp-client/src/oauth.rs#L2 file: Use a file in the Codex home directory. auto (default): Use the OS-specific keyring service if available, otherwise use a file. disabled: Skip local credential reads, writes, deletes, and OAuth login."
     },
     "mcp_optional_startup_grace_ms": {
       "description": "Milliseconds to wait for optional MCP servers while building the initial tool catalog.\n\nDefaults to 1000. Set to 0 to disable the shared grace and wait for each server's configured `startup_timeout_sec` instead.",
```

### codex-rs/core/src/agents_md.rs — project-instructions

```diff
--- rust-v0.175.0/codex-rs/core/src/agents_md.rs
+++ rust-v0.176.0/codex-rs/core/src/agents_md.rs
@@ -69,6 +76,7 @@
     }
 
     let mut remaining = config.project_doc_max_bytes;
+    let deadline = Instant::now() + PROJECT_INSTRUCTIONS_TIMEOUT;
     for turn_environment in environments.turn_environments() {
         if remaining == 0 {
             warnings.push(format!(
@@ -85,24 +93,39 @@
             .file_system_sandbox_policy()
             .has_full_disk_read_access())
         .then(|| turn_environment.sandbox_context(/*additional_permissions*/ None));
-        match read_agents_md(
+        let mut current_file = None;
+        let load = read_agents_md(
             config,
             filesystem.as_ref(),
-            &turn_environment.selection.environment_id,
-            turn_environment.cwd(),
+            &turn_environment.selection,
             remaining,
             sandbox.as_ref(),
             warnings,
-        )
-        .await
-        {
-            Ok(Some(docs)) => {
+            &mut current_file,
+        );
+        // Handle the deadline before the best-effort policy for unsandboxed I/O errors.
+        let result = timeout_at(deadline, load).await.map_err(|_| {
+            let (action, path) = match current_file.as_ref() {
+                Some(path) => ("reading", path),
+                None => ("looking for project instructions from", turn_environment.cwd()),
+            };
+            io::Error::new(
+                io::ErrorKind::TimedOut,
+                format!(
+                    "Timed out after {}s {action} `{}` in environment `{}`. Check file access, make any cloud files available offline, and try again.",
+                    PROJECT_INSTRUCTIONS_TIMEOUT.as_secs(),
+                    path.inferred_native_path_string(),
+                    turn_environment.selection.environment_id
+                ),
+            )
+        })?;
+        match result {
+            Ok(docs) => {
                 for entry in docs.entries {
                     remaining = remaining.saturating_sub(entry.contents.len());
                     loaded.entries.push(entry);
                 }
             }
-            Ok(None) => {}
             Err(error) if sandbox.is_none() => {
                 error!(
                     environment_id = turn_environment.selection.environment_id,
@@ -124,22 +147,19 @@
     Ok(loaded)
 }
 
-/// Attempt to locate and load AGENTS.md documentation.
-///
-/// On success returns `Ok(Some(loaded))` where `loaded` contains every
-/// discovered doc. If no documentation file is found the function returns
-/// `Ok(None)`. Unexpected I/O failures bubble up as `Err` so callers can
-/// decide how to handle them.
+/// Loads project instructions for one environment, returning an empty collection if none are found.
 #[tracing::instrument(name = "agents_md.load", skip_all, fields(max_total = max_total))]
 async fn read_agents_md(
     config: &Config,
     fs: &dyn ExecutorFileSystem,
-    environment_id: &str,
-    cwd: &PathUri,
+    selection: &TurnEnvironmentSelection,
     max_total: usize,
     sandbox: Option<&FileSystemSandboxContext>,
     warnings: &mut Vec<String>,
-) -> io::Result<Option<LoadedAgentsMd>> {
+    current_file: &mut Option<PathUri>,
+) -> io::Result<LoadedAgentsMd> {
+    let environment_id = &selection.environment_id;
+    let cwd = &selection.cwd;
     let paths = agents_md_paths(config, cwd, fs, sandbox).await?;
     let mut remaining = max_total;
     let mut loaded = LoadedAgentsMd::default();
@@ -154,6 +174,7 @@
             break;
         }
 
+        *current_file = Some(p.clone());
         let mut data = match fs.read_file(&p, ReadFileOptions::default(), sandbox).await {
             Ok(data) => data,
             Err(err) if err.kind() == io::ErrorKind::NotFound => continue,
@@ -180,7 +201,7 @@
                 contents: text,
                 provenance: InstructionProvenance::Project {
                     source_path: p,
-                    environment_id: environment_id.to_string(),
+                    environment_id: environment_id.clone(),
                     cwd: cwd.clone(),
                 },
             });
@@ -188,11 +209,7 @@
         }
     }
 
-    if loaded.is_empty() {
-        Ok(None)
-    } else {
-        Ok(Some(loaded))
-    }
+    Ok(loaded)
 }
 
 /// Discovers AGENTS.md files from the project root to the current working
```

### codex-rs/core/src/mcp_tool_call.rs — apps-server-approval, tool-approval-caller-0-167, tool-approval-caller-0-172

```diff
--- rust-v0.175.0/codex-rs/core/src/mcp_tool_call.rs
+++ rust-v0.176.0/codex-rs/core/src/mcp_tool_call.rs
@@ -1767,7 +1850,20 @@
     requested_reviewer: ApprovalsReviewer,
 ) -> McpToolApprovalRequirement {
     let turn_context = &step_context.turn;
-    let strict_auto_review = turn_context.strict_auto_review_enabled();
+    let strict_auto_review = turn_context.strict_auto_review_enabled()
+        || (policy.encrypted_call.is_some()
+            && [
+                turn_context.config.config_layer_stack.requirements(),
+                sess.get_config().await.config_layer_stack.requirements(),
+            ]
+            .iter()
+            .any(|requirements| {
+                requirements.auto_review_required_for_model(&step_context.settings.model_info.slug)
+                    || requirements
+                        .approvals_reviewer
+                        .can_set(&ApprovalsReviewer::User)
+                        .is_err()
+            }));
     if !strict_auto_review
         && mcp_permission_prompt_is_auto_approved(
             config.approval_policy.value(),
@@ -2229,11 +2332,31 @@
     info.connector_id.as_deref()
 }
 
+pub(crate) fn allows_mcp_elicitation(policy: AskForApproval) -> bool {
+    match policy {
+        AskForApproval::Never => false,
+        AskForApproval::Granular(policy) => policy.allows_mcp_elicitations(),
+        AskForApproval::OnRequest | AskForApproval::UnlessTrusted => true,
+    }
+}
+
 fn mcp_tool_approval_policy(
     sess: &Session,
     call: &PreparedMcpCall,
     metadata: &McpToolApprovalMetadata,
+    encrypted_call: Option<crate::guardian::EncryptedMcpCall>,
 ) -> Option<McpToolApprovalPolicy> {
+    let encrypted = codex_tools::has_encrypted_arguments(&call.tool_info().tool.input_schema);
+    if encrypted != encrypted_call.is_some()
+        || (encrypted
+            && (!call.is_host_owned_apps()
+                || !codex_connectors::connector_supports_encrypted_arguments(
+                    &call.config().plugins,
+                    metadata.connector_id.as_deref(),
+                )))
+    {
+        return None;
+    }
     let mode = if call.server_name() == CODEX_APPS_MCP_SERVER_NAME {
         let policy = app_tool_policy(call.config(), metadata, call.tool_info().tool.name.as_ref());
         if !policy.enabled {
```

### codex-rs/core/src/tools/approvals.rs — permission-hook-decision

```diff
--- rust-v0.175.0/codex-rs/core/src/tools/approvals.rs
+++ rust-v0.176.0/codex-rs/core/src/tools/approvals.rs
@@ -601,6 +601,8 @@
 
         // Hook denials always win. Managed checkpoints require a person even
         // when a hook allows the action or the session uses automatic review.
+        let needs_verdict = ctx.requires_human_approval()
+            || (ctx.strict_auto_review && ctx.review_context.encrypted_mcp_call.is_some());
         let mut resolution = match run_permission_request_hooks(
             self,
             &ctx.review_context,
@@ -610,13 +612,11 @@
         )
         .await
         {
-            Some(PermissionRequestDecision::Allow) if !ctx.requires_human_approval() => {
-                ApprovalResolution {
-                    decision: ReviewDecision::Approved,
-                    source: ApprovalResolutionSource::Hook,
-                    cancellation_reason: None,
-                }
-            }
+            Some(PermissionRequestDecision::Allow) if !needs_verdict => ApprovalResolution {
+                decision: ReviewDecision::Approved,
+                source: ApprovalResolutionSource::Hook,
+                cancellation_reason: None,
+            },
             Some(PermissionRequestDecision::Deny { message }) => ApprovalResolution {
                 decision: ReviewDecision::denied(message),
                 source: ApprovalResolutionSource::Hook,
```

### codex-rs/core/src/unified_exec/process_manager.rs — terminal-sandbox, terminal-write

```diff
--- rust-v0.175.0/codex-rs/core/src/unified_exec/process_manager.rs
+++ rust-v0.176.0/codex-rs/core/src/unified_exec/process_manager.rs
@@ -523,8 +562,12 @@
         &self,
         request: ExecCommandRequest,
         context: &UnifiedExecContext,
-        mut completion: Option<&mut Completion<'_>>,
+        mode: ExecMode<'_, '_>,
     ) -> Result<ExecCommandToolOutput, UnifiedExecError> {
+        let (mut completion, publishing) = match mode {
+            ExecMode::Resumable { publishing } => (None, Some(publishing)),
+            ExecMode::OneShot(completion) => (Some(completion), None),
+        };
         let prepared = &request.prepared;
         let command = &prepared.resolved.command;
         let cwd = prepared.cwd.clone();
@@ -1076,23 +1151,14 @@
                 } else {
                     return Err(UnifiedExecError::StdinClosed);
                 }
-            } else {
-                match process.write(request.input.as_bytes()).await {
-                    Ok(()) => {
-                        // Give the remote process a brief window to react so that we are
-                        // more likely to capture its output in the poll below.
-                        tokio::time::sleep(Duration::from_millis(100)).await;
-                    }
-                    Err(err) => {
-                        if !process.has_exited() {
-                            if matches!(err, UnifiedExecError::ProcessFailed { .. }) {
-                                process.terminate();
-                                self.release_process(process_id, Some(locked_process)).await;
-                            }
-                            return Err(err);
-                        }
-                    }
+            } else if let Err(err) = process.write(request.input.as_bytes()).await
+                && !process.has_exited()
+            {
+                if matches!(err, UnifiedExecError::ProcessFailed { .. }) {
+                    process.terminate();
+                    self.release_process(process_id, Some(locked_process)).await;
                 }
+                return Err(err);
             }
         }
```

### codex-rs/protocol/src/protocol.rs — approval, sandbox

```diff
--- rust-v0.175.0/codex-rs/protocol/src/protocol.rs
+++ rust-v0.176.0/codex-rs/protocol/src/protocol.rs
@@ -60,8 +60,6 @@
 use crate::parse_command::ParsedCommand;
 use crate::plan_tool::UpdatePlanArgs;
 use crate::request_permissions::RequestPermissionsEvent;
-use crate::request_permissions::RequestPermissionsResponse;
-use crate::request_user_input::RequestUserInputResponse;
 use crate::response_item_id::OptionalWireItemId;
 use crate::turn_input::CyberAccessProgram;
 use crate::turn_input::SuspendTurnOutcome;
@@ -859,24 +857,6 @@
         meta: Option<Value>,
     },
 
-    /// Resolve a request_user_input tool call.
-    #[debug("UserInputAnswer {{ id: {id:?} }}")]
-    UserInputAnswer {
-        /// Turn id for the in-flight request.
-        id: String,
-        /// User-provided answers.
-        response: RequestUserInputResponse,
-    },
-
-    /// Resolve a request_permissions tool call.
-    #[debug("RequestPermissionsResponse {{ id: {id:?}, scope: {:?}, strict_auto_review: {} }}", response.scope, response.strict_auto_review)]
-    RequestPermissionsResponse {
-        /// Call id for the in-flight request.
-        id: String,
-        /// User-granted permissions.
-        response: RequestPermissionsResponse,
-    },
-
     /// Resolve a dynamic tool call request.
     #[debug("DynamicToolResponse {{ id: {id:?}, success: {} }}", response.success)]
     DynamicToolResponse {
@@ -1148,8 +1128,6 @@
             Self::ExecApproval { .. } => "exec_approval",
             Self::PatchApproval { .. } | Self::CancelPatchApproval { .. } => "patch_approval",
             Self::ResolveElicitation { .. } => "resolve_elicitation",
-            Self::UserInputAnswer { .. } => "user_input_answer",
-            Self::RequestPermissionsResponse { .. } => "request_permissions_response",
             Self::DynamicToolResponse { .. } | Self::DynamicToolResult { .. } => {
                 "dynamic_tool_response"
             }
@@ -1688,6 +1666,14 @@
     #[ts(skip)]
     NetworkApprovalResolved {
         approval_id: String,
+    },
+
+    /// Live client diagnostic. It belongs to the requesting turn and does not fail it.
+    #[serde(skip)]
+    #[schemars(skip)]
+    #[ts(skip)]
+    PermissionReplyError {
+        message: String,
     },
 
     RequestPermissions(RequestPermissionsEvent),
@@ -2494,6 +2480,10 @@
     #[ts(optional)]
     pub root_turn_id: Option<String>,
     pub turn_id: String,
+    /// Opaque identifier supplied by the caller when starting this turn.
+    #[serde(default, skip_serializing_if = "Option::is_none")]
+    #[ts(optional)]
+    pub client_turn_id: Option<String>,
     pub last_agent_message: Option<String>,
     /// Terminal error details when the turn completed unsuccessfully.
     #[serde(default, skip_serializing_if = "Option::is_none")]
@@ -2525,6 +2515,10 @@
     #[ts(optional)]
     pub turn_attribution: Option<crate::turn_input::TurnAttribution>,
     pub turn_id: String,
+    /// Opaque identifier supplied by the caller when starting this turn.
+    #[serde(default, skip_serializing_if = "Option::is_none")]
+    #[ts(optional)]
+    pub client_turn_id: Option<String>,
     /// ID of the originating turn in the root thread; equals `turn_id` for root turns.
     #[serde(default, skip_serializing_if = "Option::is_none")]
     #[ts(optional)]
@@ -2563,6 +2557,9 @@
 
 #[derive(Debug, Clone, Deserialize, Serialize, PartialEq, JsonSchema, TS)]
 pub struct ThreadSettingsSnapshot {
+    #[serde(default, skip_serializing_if = "Option::is_none")]
+    #[ts(optional)]
+    pub spawn_environment_ids: Option<Vec<String>>,
     #[serde(default, skip_serializing_if = "Option::is_none")]
     #[ts(optional)]
     pub spawn_service_tier_override: Option<SpawnServiceTierOverride>,
@@ -4767,6 +4764,10 @@
     #[ts(optional)]
     pub root_turn_id: Option<String>,
     pub turn_id: Option<String>,
+    /// Opaque identifier supplied by the caller when starting this turn.
+    #[serde(default, skip_serializing_if = "Option::is_none")]
+    #[ts(optional)]
+    pub client_turn_id: Option<String>,
     pub reason: TurnAbortReason,
     /// Optional error describing why the turn was interrupted.
     #[serde(default, skip_serializing_if = "Option::is_none")]
@@ -5173,6 +5174,7 @@
                                 name: "lookup_ticket".to_string(),
                                 description: "Look up a ticket".to_string(),
                                 input_schema: json!({"type": "object", "properties": {}}),
+                                output_schema: None,
                                 defer_loading: true,
                             },
                         ),
@@ -5181,6 +5183,7 @@
                                 name: "update_ticket".to_string(),
                                 description: "Update a ticket".to_string(),
                                 input_schema: json!({"type": "object", "properties": {}}),
+                                output_schema: None,
                                 defer_loading: false,
                             },
                         ),
@@ -6696,6 +6699,20 @@
     }
 
     #[test]
+    fn turn_complete_event_deserializes_without_client_turn_id() -> Result<()> {
+        let event: EventMsg = serde_json::from_value(json!({
+            "type": "task_complete",
+            "turn_id": "turn-1",
+        }))?;
+        let EventMsg::TurnComplete(event) = event else {
+            panic!("expected turn complete event");
+        };
+        assert_eq!(event.turn_id, "turn-1");
+        assert_eq!(event.client_turn_id, None);
+        Ok(())
+    }
+
+    #[test]
     fn turn_aborted_event_deserializes_without_turn_id() -> Result<()> {
         let event: EventMsg = serde_json::from_value(json!({
             "type": "turn_aborted",
@@ -6706,10 +6723,11 @@
             EventMsg::TurnAborted(TurnAbortedEvent {
                 turn_id,
                 root_turn_id,
+                client_turn_id,
                 reason,
                 ..
             }) => {
-                assert_eq!((turn_id, root_turn_id), (None, None));
+                assert_eq!((turn_id, root_turn_id, client_turn_id), (None, None, None));
                 assert_eq!(reason, TurnAbortReason::Interrupted);
             }
             _ => panic!("expected turn_aborted event"),
```

### Configuration fields

[Schema at this release](https://github.com/openai/codex/blob/131c5624e2f3e6f26b062c41594b1a53d8eb1981/codex-rs/core/config.schema.json)

- Added: `features.code_mode_schema_composition`
- Added: `features.compress_skill_paths`
- Added: `features.config_tools`
- Added: `features.defer_async_user_messaging`
- Added: `features.defer_environment_context`
- Added: `features.defer_goal_tools`
- Added: `features.guardian_audio_transcription`
- Changed: `features.guardianv2.sync_elastic_budgeting`
- Added: `features.hide_model_catalog_in_context`
- Added: `features.model_catalog_lookup`
- Changed: `features.multi_agent_v2.disable_direct_message`
- Added: `features.multi_agent_v2.expose_spawn_agent_environment_ids`
- Added: `features.omit_tool_namespace_descriptions`
- Added: `features.tui_dots`
- Changed: `mcp_oauth_credentials_store`
- Changed: `plugins.*.mcp_servers.*.enabled`
- Added: `profiles.*.features.code_mode_schema_composition`
- Added: `profiles.*.features.compress_skill_paths`
- Added: `profiles.*.features.config_tools`
- Added: `profiles.*.features.defer_async_user_messaging`
- Added: `profiles.*.features.defer_environment_context`
- Added: `profiles.*.features.defer_goal_tools`
- Added: `profiles.*.features.guardian_audio_transcription`
- Changed: `profiles.*.features.guardianv2.sync_elastic_budgeting`
- Added: `profiles.*.features.hide_model_catalog_in_context`
- Added: `profiles.*.features.model_catalog_lookup`
- Changed: `profiles.*.features.multi_agent_v2.disable_direct_message`
- Added: `profiles.*.features.multi_agent_v2.expose_spawn_agent_environment_ids`
- Added: `profiles.*.features.omit_tool_namespace_descriptions`
- Added: `profiles.*.features.tui_dots`
- Changed: `tui.keymap`
- Changed: `tui.keymap.chat`
- Added: `tui.keymap.chat.scroll_down`
- Added: `tui.keymap.chat.scroll_down[]`
- Added: `tui.keymap.chat.scroll_up`
- Added: `tui.keymap.chat.scroll_up[]`

## rust-v0.176.0 → rust-v0.176.1

Commit: `75de2b373cf20b75481c3891b40188a36838e73b`

No changed cited ranges.

### Configuration fields

[Schema at this release](https://github.com/openai/codex/blob/75de2b373cf20b75481c3891b40188a36838e73b/codex-rs/core/config.schema.json)

No schema field changes.

## rust-v0.176.1 → rust-v0.177.0

Commit: `bc9a4ef2a0554de1e1f8f31733098cf4879efcab`

### codex-rs/config/src/types.rs — apps

```diff
--- rust-v0.176.1/codex-rs/config/src/types.rs
+++ rust-v0.177.0/codex-rs/config/src/types.rs
@@ -644,6 +644,8 @@
 #[serde(rename_all = "kebab-case")]
 pub enum OtelExporterKind {
     None,
+    /// Binary OTLP/HTTP to the managed inference gateway using its saved OAuth login.
+    Gateway,
     Statsig,
     OtlpHttp {
         endpoint: String,
@@ -662,6 +664,16 @@
         #[serde(default)]
         tls: Option<OtelTlsConfig>,
     },
+}
+
+impl OtelExporterKind {
+    /// Explicit OTLP destinations still require separate opt-ins for content logging.
+    pub fn is_explicit_otlp(&self) -> bool {
+        match self {
+            Self::Gateway | Self::OtlpHttp { .. } | Self::OtlpGrpc { .. } => true,
+            Self::None | Self::Statsig => false,
+        }
+    }
 }
 
 /// OTEL settings loaded from config.toml. Fields are optional so we can apply defaults.
@@ -748,20 +760,12 @@
 impl OtelConfig {
     /// Response text requires a separate opt-in and an explicit OTLP log destination.
     pub fn agent_response_logging_enabled(&self) -> bool {
-        self.log_agent_responses
-            && matches!(
-                self.exporter,
-                OtelExporterKind::OtlpHttp { .. } | OtelExporterKind::OtlpGrpc { .. }
-            )
+        self.log_agent_responses && self.exporter.is_explicit_otlp()
     }
 
     /// Assessment text requires an explicit opt-in and an OTLP log destination.
     pub fn guardian_assessment_logging_enabled(&self) -> bool {
-        self.log_guardian_assessments
-            && matches!(
-                self.exporter,
-                OtelExporterKind::OtlpHttp { .. } | OtelExporterKind::OtlpGrpc { .. }
-            )
+        self.log_guardian_assessments && self.exporter.is_explicit_otlp()
     }
 }
```

### codex-rs/core/config.schema.json — schema

```diff
--- rust-v0.176.1/codex-rs/core/config.schema.json
+++ rust-v0.177.0/codex-rs/core/config.schema.json
@@ -1031,6 +1031,9 @@
               "type": "boolean"
             },
             "defer_async_user_messaging": {
+              "type": "boolean"
+            },
+            "defer_current_time_tool": {
               "type": "boolean"
             },
             "defer_environment_context": {
@@ -4336,6 +4339,13 @@
           "type": "string"
         },
         {
+          "description": "Binary OTLP/HTTP to the managed inference gateway using its saved OAuth login.",
+          "enum": [
+            "gateway"
+          ],
+          "type": "string"
+        },
+        {
           "additionalProperties": false,
           "properties": {
             "otlp-http": {
@@ -5864,6 +5874,7 @@
               "cancel_operator": null,
               "change_to_line_end": null,
               "delete_char": null,
+              "delete_char_backward": null,
               "delete_to_line_end": null,
               "enter_insert": null,
               "enter_replace_mode": null,
@@ -5884,6 +5895,7 @@
               "open_line_above": null,
               "open_line_below": null,
               "paste_after": null,
+              "paste_before": null,
               "redo": null,
               "repeat_last_change": null,
               "replace_char": null,
@@ -5891,6 +5903,7 @@
               "start_delete_operator": null,
               "start_yank_operator": null,
               "substitute_char": null,
+              "substitute_line": null,
               "till_backward": null,
               "till_forward": null,
               "undo": null,
@@ -7159,6 +7172,7 @@
             "cancel_operator": null,
             "change_to_line_end": null,
             "delete_char": null,
+            "delete_char_backward": null,
             "delete_to_line_end": null,
             "enter_insert": null,
             "enter_replace_mode": null,
@@ -7179,6 +7193,7 @@
             "open_line_above": null,
             "open_line_below": null,
             "paste_after": null,
+            "paste_before": null,
             "redo": null,
             "repeat_last_change": null,
             "replace_char": null,
@@ -7186,6 +7201,7 @@
             "start_delete_operator": null,
             "start_yank_operator": null,
             "substitute_char": null,
+            "substitute_line": null,
             "till_backward": null,
             "till_forward": null,
             "undo": null,
@@ -7534,6 +7550,14 @@
           ],
           "description": "Delete character under cursor (`x`)."
         },
+        "delete_char_backward": {
+          "allOf": [
+            {
+              "$ref": "#/definitions/KeybindingsSpec"
+            }
+          ],
+          "description": "Delete the character before the cursor (`X`)."
+        },
         "delete_to_line_end": {
           "allOf": [
             {
@@ -7694,6 +7718,14 @@
           ],
           "description": "Paste after cursor (`p`)."
         },
+        "paste_before": {
+          "allOf": [
+            {
+              "$ref": "#/definitions/KeybindingsSpec"
+            }
+          ],
+          "description": "Paste before cursor or above the current line (`P`)."
+        },
         "redo": {
           "allOf": [
             {
@@ -7749,6 +7781,14 @@
             }
           ],
           "description": "Delete character under cursor and enter insert mode (`s`)."
+        },
+        "substitute_line": {
+          "allOf": [
+            {
+              "$ref": "#/definitions/KeybindingsSpec"
+            }
+          ],
+          "description": "Change the current line and enter insert mode (`S`)."
         },
         "till_backward": {
           "allOf": [
@@ -8593,6 +8633,9 @@
           "type": "boolean"
         },
         "defer_async_user_messaging": {
+          "type": "boolean"
+        },
+        "defer_current_time_tool": {
           "type": "boolean"
         },
         "defer_environment_context": {
```

### codex-rs/core/src/hook_runtime.rs — hook-pre-tool-stop

```diff
--- rust-v0.176.1/codex-rs/core/src/hook_runtime.rs
+++ rust-v0.177.0/codex-rs/core/src/hook_runtime.rs
@@ -293,12 +293,8 @@
 
     let reason = reason.trim_end_matches('.');
 
-    if (tool_name.name() == "Bash" || tool_name.name() == "apply_patch")
-        && let Some(command) = tool_input.get("command").and_then(Value::as_str)
-    {
-        PreToolUseHookResult::Blocked(format!(
-            "Command blocked by PreToolUse hook: {reason}. Command: {command}"
-        ))
+    if matches!(tool_name.name(), "Bash" | "apply_patch") {
+        PreToolUseHookResult::Blocked(format!("Command blocked by PreToolUse hook: {reason}"))
     } else {
         PreToolUseHookResult::Blocked(format!(
             "Tool call blocked by PreToolUse hook: {reason}. Tool: {}",
```

### codex-rs/core/src/mcp_skill_dependencies.rs — skill-mcp

```diff
--- rust-v0.176.1/codex-rs/core/src/mcp_skill_dependencies.rs
+++ rust-v0.177.0/codex-rs/core/src/mcp_skill_dependencies.rs
@@ -52,10 +52,14 @@
     }
 
     let config = turn_context.config.clone();
-    if mentioned_skills.is_empty()
-        || !config
-            .features
-            .enabled(codex_features::Feature::SkillMcpDependencyInstall)
+    if !config
+        .features
+        .enabled(codex_features::Feature::SkillMcpDependencyInstall)
+        || mentioned_skills
+            .iter()
+            .flat_map(mcp_dependencies)
+            .next()
+            .is_none()
     {
         return;
     }
```

### codex-rs/protocol/src/protocol.rs — approval, sandbox

```diff
--- rust-v0.176.1/codex-rs/protocol/src/protocol.rs
+++ rust-v0.177.0/codex-rs/protocol/src/protocol.rs
@@ -4,6 +4,7 @@
 //! between user and agent.
 
 use std::collections::BTreeMap;
+use std::collections::BTreeSet;
 use std::collections::HashMap;
 use std::fmt;
 use std::ops::Mul;
@@ -1310,6 +1311,10 @@
     /// By construction, these subpaths are all under `root`.
     pub read_only_subpaths: Vec<AbsolutePathBuf>,
 
+    /// Entries protected from replacement in their physical and root-local spellings.
+    #[schemars(skip)]
+    pub protected_entries: BTreeSet<AbsolutePathBuf>,
+
     /// Workspace metadata path names that must not be created or replaced under
     /// `root` unless the policy grants an explicit write rule for that metadata
     /// path.
@@ -1330,7 +1335,11 @@
             }
         }
 
-        !self.path_contains_protected_metadata_name(path)
+        !self
+            .protected_entries
+            .iter()
+            .any(|entry| entry.as_path() == path)
+            && !self.path_contains_protected_metadata_name(path)
     }
 
     fn path_contains_protected_metadata_name(&self, path: &Path) -> bool {
@@ -1501,6 +1510,7 @@
                                 protect_missing_dot_codex,
                             ),
                             protected_metadata_names: Vec::new(),
+                            protected_entries: BTreeSet::new(),
                             root: writable_root,
                         }
                     })
```

### Configuration fields

[Schema at this release](https://github.com/openai/codex/blob/bc9a4ef2a0554de1e1f8f31733098cf4879efcab/codex-rs/core/config.schema.json)

- Added: `features.defer_current_time_tool`
- Changed: `otel.exporter`
- Changed: `otel.metrics_exporter`
- Changed: `otel.trace_exporter`
- Added: `profiles.*.features.defer_current_time_tool`
- Changed: `tui.keymap`
- Changed: `tui.keymap.vim_normal`
- Added: `tui.keymap.vim_normal.delete_char_backward`
- Added: `tui.keymap.vim_normal.delete_char_backward[]`
- Added: `tui.keymap.vim_normal.paste_before`
- Added: `tui.keymap.vim_normal.paste_before[]`
- Added: `tui.keymap.vim_normal.substitute_line`
- Added: `tui.keymap.vim_normal.substitute_line[]`

## rust-v0.177.0 → rust-v0.177.1

Commit: `68bee04c62461278e97c4b88a9b04770aaa8539b`

No changed cited ranges.

### Configuration fields

[Schema at this release](https://github.com/openai/codex/blob/68bee04c62461278e97c4b88a9b04770aaa8539b/codex-rs/core/config.schema.json)

No schema field changes.

## rust-v0.177.1 → rust-v0.177.2

Commit: `50f488a05be806686c5a512dd32044d8ded0b3ac`

No changed cited ranges.

### Configuration fields

[Schema at this release](https://github.com/openai/codex/blob/50f488a05be806686c5a512dd32044d8ded0b3ac/codex-rs/core/config.schema.json)

No schema field changes.

## rust-v0.177.2 → rust-v0.177.3

Commit: `58a34cdec07973026e933ce8ee6d436df11d22b9`

No changed cited ranges.

### Configuration fields

[Schema at this release](https://github.com/openai/codex/blob/58a34cdec07973026e933ce8ee6d436df11d22b9/codex-rs/core/config.schema.json)

No schema field changes.

## rust-v0.177.3 → rust-v0.177.4

Commit: `50c90d2e9294930c2a5ee77eb106498f1e2a096e`

No changed cited ranges.

### Configuration fields

[Schema at this release](https://github.com/openai/codex/blob/50c90d2e9294930c2a5ee77eb106498f1e2a096e/codex-rs/core/config.schema.json)

No schema field changes.

## rust-v0.177.4 → rust-v0.178.0

Commit: `1009efd55b938f3e7c7e04d2ca19e4e54b2d389d`

### codex-rs/config/src/config_requirements.rs — requirement-constraints

```diff
--- rust-v0.177.4/codex-rs/config/src/config_requirements.rs
+++ rust-v0.178.0/codex-rs/config/src/config_requirements.rs
@@ -2537,7 +2553,7 @@
 
                 let requirement_source_for_error = requirement_source.clone();
                 let constrained = Constrained::new(default_permission_profile, move |candidate| {
-                    let mode = sandbox_mode_requirement_for_permission_profile(candidate);
+                    let mode = SandboxModeRequirement::for_allowlist(candidate);
                     if modes.contains(&mode) {
                         Ok(())
                     } else {
```

### codex-rs/config/src/types.rs — apps

```diff
--- rust-v0.177.4/codex-rs/config/src/types.rs
+++ rust-v0.178.0/codex-rs/config/src/types.rs
@@ -618,6 +618,37 @@
     pub apps: HashMap<String, AppConfig>,
 }
 
+impl AppsConfigToml {
+    /// Restore normal approval checks wherever an app preference preapproves a tool.
+    /// Preserve omitted modes so they still inherit from their enclosing scope.
+    pub fn remove_tool_preapprovals(&mut self) {
+        fn normalize(mode: &mut Option<AppToolApproval>) {
+            match mode {
+                Some(AppToolApproval::Approve) => *mode = Some(AppToolApproval::Auto),
+                Some(AppToolApproval::Auto | AppToolApproval::Prompt | AppToolApproval::Writes)
+                | None => {}
+            }
+        }
+
+        if let Some(defaults) = &mut self.default {
+            normalize(&mut defaults.default_tools_approval_mode);
+        }
+        for app in self.apps.values_mut() {
+            normalize(&mut app.default_tools_approval_mode);
+            if let Some(tools) = &mut app.tools {
+                for tool in tools.tools.values_mut() {
+                    normalize(&mut tool.approval_mode);
+                }
+            }
+            if let Some(links) = &mut app.links {
+                for link in links.links.values_mut() {
+                    normalize(&mut link.default_tools_approval_mode);
+                }
+            }
+        }
+    }
+}
+
 // ===== OTEL configuration =====
 
 #[derive(Serialize, Deserialize, Debug, Clone, PartialEq, JsonSchema)]
@@ -1064,7 +1095,8 @@
 
     /// Controls whether the TUI uses the terminal's alternate screen buffer.
     ///
-    /// - `auto` (default): Use alternate screen.
+    /// - `auto` (default): Use the alternate screen unless the SSH terminal needs
+    ///   native scrollback for text selection and copying.
     /// - `always`: Always use alternate screen.
     /// - `never`: Never use alternate screen (inline mode only, preserves scrollback).
     #[serde(default)]
```

### codex-rs/core-plugins/src/store.rs — plugin-install, plugin-store

```diff
--- rust-v0.177.4/codex-rs/core-plugins/src/store.rs
+++ rust-v0.178.0/codex-rs/core-plugins/src/store.rs
@@ -1,764 +0,0 @@
-use crate::command_migration::migrate_plugin_commands;
-use crate::manifest::ManifestCache;
-use crate::manifest::PluginManifest;
-use crate::manifest::PluginManifestFormat;
-use crate::manifest::load_plugin_manifest;
-use crate::manifest::parse_plugin_manifest;
-use codex_plugin::PluginId;
-use codex_plugin::validate_plugin_segment;
-use codex_utils_absolute_path::AbsolutePathBuf;
-use codex_utils_plugins::AgentPluginSchemaStatus;
-use codex_utils_plugins::agent_plugin_schema_status;
-use codex_utils_plugins::find_plugin_manifest_path;
-use serde::Deserialize;
-use serde_json::Value as JsonValue;
-use sha2::Digest;
-use sha2::Sha256;
-use std::cmp::Ordering;
-use std::fs;
-use std::io;
-use std::io::Write;
-use std::path::Path;
-use std::path::PathBuf;
-use std::sync::Arc;
-
-pub use codex_core_plugin_common::installed::DEFAULT_PLUGIN_VERSION;
-pub use codex_core_plugin_common::installed::PLUGINS_CACHE_DIR;
-pub const PLUGINS_DATA_DIR: &str = "plugins/data";
-const AGENT_PLUGINS_DATA_DIR: &str = "agent-plugins";
-use codex_core_plugin_common::installed::REMOTE_PLUGIN_INSTALL_METADATA_FILE;
-use codex_core_plugin_common::installed::REMOTE_PLUGIN_INSTALL_METADATA_SCHEMA_VERSION;
-const DEFAULT_AGENT_PLUGIN_VERSION: &str = "1.0.0";
-
-use codex_core_plugin_common::installed::RemotePluginInstallMetadata;
-
-#[derive(Debug, Clone, PartialEq, Eq)]
-pub struct PluginInstallResult {
-    pub plugin_id: PluginId,
-    pub plugin_version: String,
-    pub installed_path: AbsolutePathBuf,
-}
-
-#[derive(Debug, Clone)]
-pub struct PluginStore {
-    pub(crate) manifest_cache: Arc<ManifestCache>,
-    codex_home: AbsolutePathBuf,
-    root: AbsolutePathBuf,
-    data_root: AbsolutePathBuf,
-}
-
-pub(crate) struct ActivePluginInstallation {
-    pub(crate) plugin_id: PluginId,
-    pub(crate) root: AbsolutePathBuf,
-    remote_plugin_install_metadata_path: AbsolutePathBuf,
-}
-
-impl ActivePluginInstallation {
-    pub(crate) fn persisted_remote_plugin_id(&self) -> Result<Option<String>, PluginStoreError> {
-        let contents = match fs::read_to_string(self.remote_plugin_install_metadata_path.as_path())
-        {
-            Ok(contents) => contents,
-            Err(err) if err.kind() == io::ErrorKind::NotFound => return Ok(None),
-            Err(err) => {
-                return Err(PluginStoreError::io(
-                    "failed to read remote plugin install metadata",
-                    err,
-                ));
-            }
-        };
-        codex_core_plugin_common::installed::parse_remote_plugin_id(&contents)
-            .map(Some)
-            .map_err(PluginStoreError::Invalid)
-    }
-}
-
-#[derive(Clone, Copy)]
-enum InstallManifest<'a> {
-    OnDisk,
-    Fallback(&'a str),
-}
-
-impl PluginStore {
-    pub fn new(codex_home: PathBuf) -> Self {
-        Self::try_new(codex_home)
-            .unwrap_or_else(|err| panic!("plugin cache root should be absolute: {err}"))
-    }
-
-    pub fn try_new(codex_home: PathBuf) -> Result<Self, PluginStoreError> {
-        let root = AbsolutePathBuf::from_absolute_path_checked(codex_home.join(PLUGINS_CACHE_DIR))
-            .map_err(|err| PluginStoreError::io("failed to resolve plugin cache root", err))?;
-        let data_root =
-            AbsolutePathBuf::from_absolute_path_checked(codex_home.join(PLUGINS_DATA_DIR))
-                .map_err(|err| PluginStoreError::io("failed to resolve plugin data root", err))?;
-        let codex_home = AbsolutePathBuf::from_absolute_path_checked(codex_home)
-            .map_err(|err| PluginStoreError::io("failed to resolve Codex home", err))?;
-
-        Ok(Self {
-            manifest_cache: Arc::new(ManifestCache::default()),
-            codex_home,
-            root,
-            data_root,
-        })
-    }
-
-    pub fn root(&self) -> &AbsolutePathBuf {
-        &self.root
-    }
-
-    pub(crate) fn codex_home(&self) -> &AbsolutePathBuf {
-        &self.codex_home
-    }
-
-    pub fn plugin_base_root(&self, plugin_id: &PluginId) -> AbsolutePathBuf {
-        self.root
-            .join(&plugin_id.marketplace_name)
-            .join(&plugin_id.plugin_name)
-    }
-
-    pub fn plugin_root(&self, plugin_id: &PluginId, plugin_version: &str) -> AbsolutePathBuf {
-        self.plugin_base_root(plugin_id).join(plugin_version)
-    }
-
-    pub fn plugin_data_root(&self, plugin_id: &PluginId) -> AbsolutePathBuf {
-        self.data_root.join(format!(
-            "{}-{}",
-            plugin_id.plugin_name, plugin_id.marketplace_name
-        ))
-    }
-
-    pub(crate) fn agent_plugin_data_root(&self, plugin_id: &PluginId) -> AbsolutePathBuf {
-        let mut digest = Sha256::new();
-        digest.update(plugin_id.marketplace_name.as_bytes());
-        digest.update([0]);
-        digest.update(plugin_id.plugin_name.as_bytes());
-        self.data_root
-            .join(AGENT_PLUGINS_DATA_DIR)
-            .join(hex_prefix(&digest.finalize(), /*count*/ 32))
-    }
-
-    pub(crate) fn plugin_data_root_for_format(
-        &self,
-        plugin_id: &PluginId,
-        manifest_format: PluginManifestFormat,
-    ) -> AbsolutePathBuf {
-        match manifest_format {
-            PluginManifestFormat::AgentPlugin => self.agent_plugin_data_root(plugin_id),
-            PluginManifestFormat::Legacy => self.plugin_data_root(plugin_id),
-        }
-    }
-
-    pub fn active_plugin_version(&self, plugin_id: &PluginId) -> Option<String> {
-        codex_core_plugin_common::installed::active_plugin_version(
-            &self.plugin_base_root(plugin_id),
-        )
-    }
-
-    pub fn active_plugin_root(&self, plugin_id: &PluginId) -> Option<AbsolutePathBuf> {
-        self.active_plugin_version(plugin_id)
-            .map(|plugin_version| self.plugin_root(plugin_id, &plugin_version))
-    }
-
-    pub(crate) fn active_plugin_installation(
-        &self,
-        plugin_id: &PluginId,
-    ) -> Option<ActivePluginInstallation> {
-        Some(ActivePluginInstallation {
-            plugin_id: plugin_id.clone(),
-            root: self.active_plugin_root(plugin_id)?,
-            remote_plugin_install_metadata_path: self
-                .remote_plugin_install_metadata_path(plugin_id),
-        })
-    }
-
-    pub fn is_installed(&self, plugin_id: &PluginId) -> bool {
-        self.active_plugin_version(plugin_id).is_some()
-    }
-
-    pub fn remote_plugin_id(
-        &self,
-        plugin_id: &PluginId,
-    ) -> Result<Option<String>, PluginStoreError> {
-        let Some(installation) = self.active_plugin_installation(plugin_id) else {
-            return Ok(None);
-        };
-        installation.persisted_remote_plugin_id()
-    }
-
-    pub fn write_remote_plugin_id(
-        &self,
-        plugin_id: &PluginId,
-        remote_plugin_id: &str,
-    ) -> Result<(), PluginStoreError> {
-        if !self.is_installed(plugin_id) {
-            return Err(PluginStoreError::Invalid(format!(
-                "cannot write remote identity for uninstalled plugin `{}`",
-                plugin_id.as_key()
-            )));
-        }
-        let remote_plugin_id = remote_plugin_id.trim();
-        if remote_plugin_id.is_empty() {
-            return Err(PluginStoreError::Invalid(
-                "invalid remote plugin install metadata: remote plugin id must not be blank"
-                    .to_string(),
-            ));
-        }
-        let path = self.remote_plugin_install_metadata_path(plugin_id);
-        let parent = path.as_path().parent().ok_or_else(|| {
-            PluginStoreError::Invalid(format!(
-                "remote plugin install metadata path has no parent: {}",
-                path.display()
-            ))
-        })?;
-        let mut contents = serde_json::to_vec_pretty(&RemotePluginInstallMetadata {
-            schema_version: REMOTE_PLUGIN_INSTALL_METADATA_SCHEMA_VERSION,
-            remote_plugin_id: remote_plugin_id.to_string(),
-        })
-        .map_err(|err| {
-            PluginStoreError::Invalid(format!(
-                "failed to serialize remote plugin install metadata: {err}"
-            ))
-        })?;
-        contents.push(b'\n');
-        let mut temporary = tempfile::NamedTempFile::new_in(parent).map_err(|err| {
-            PluginStoreError::io(
-                "failed to create temporary remote plugin install metadata",
-                err,
-            )
-        })?;
-        temporary.write_all(&contents).map_err(|err| {
-            PluginStoreError::io("failed to write remote plugin install metadata", err)
-        })?;
-        temporary.as_file_mut().flush().map_err(|err| {
-            PluginStoreError::io("failed to flush remote plugin install metadata", err)
-        })?;
-        temporary.persist(path.as_path()).map_err(|err| {
-            PluginStoreError::io(
-                "failed to persist remote plugin install metadata",
-                err.error,
-            )
-        })?;
-        Ok(())
-    }
-
-    pub fn install(
-        &self,
-        source_path: AbsolutePathBuf,
-        plugin_id: PluginId,
-    ) -> Result<PluginInstallResult, PluginStoreError> {
-        self.install_with_manifest(source_path, plugin_id, InstallManifest::OnDisk)
-    }
-
-    pub(crate) fn install_with_fallback_manifest(
-        &self,
-        source_path: AbsolutePathBuf,
-        plugin_id: PluginId,
-        manifest_contents: &str,
-    ) -> Result<PluginInstallResult, PluginStoreError> {
-        self.install_with_manifest(
-            source_path,
-            plugin_id,
-            InstallManifest::Fallback(manifest_contents),
-        )
-    }
-
-    pub fn install_with_version(
-        &self,
-        source_path: AbsolutePathBuf,
-        plugin_id: PluginId,
-        plugin_version: String,
-    ) -> Result<PluginInstallResult, PluginStoreError> {
-        self.install_with_version_and_manifest(
-            source_path,
-            plugin_id,
-            plugin_version,
-            InstallManifest::OnDisk,
-        )
-    }
-
-    pub(crate) fn install_with_version_and_fallback_manifest(
-        &self,
-        source_path: AbsolutePathBuf,
-        plugin_id: PluginId,
-        plugin_version: String,
-        manifest_contents: &str,
-    ) -> Result<PluginInstallResult, PluginStoreError> {
-        self.install_with_version_and_manifest(
-            source_path,
-            plugin_id,
-            plugin_version,
-            InstallManifest::Fallback(manifest_contents),
-        )
-    }
-
-    fn install_with_manifest(
-        &self,
-        source_path: AbsolutePathBuf,
-        plugin_id: PluginId,
-        manifest: InstallManifest<'_>,
-    ) -> Result<PluginInstallResult, PluginStoreError> {
-        let manifest = resolve_install_manifest(source_path.as_path(), manifest);
-        let plugin_version = plugin_version_for_install_manifest(source_path.as_path(), manifest)?;
-        self.install_with_version_and_manifest(source_path, plugin_id, plugin_version, manifest)
-    }
-
-    fn install_with_version_and_manifest(
-        &self,
-        source_path: AbsolutePathBuf,
-        plugin_id: PluginId,
-        plugin_version: String,
-        manifest: InstallManifest<'_>,
-    ) -> Result<PluginInstallResult, PluginStoreError> {
-        if !source_path.as_path().is_dir() {
-            return Err(PluginStoreError::Invalid(format!(
-                "plugin source path is not a directory: {}",
-                source_path.display()
-            )));
-        }
-
-        let manifest = resolve_install_manifest(source_path.as_path(), manifest);
-        let plugin_name = plugin_name_for_source(source_path.as_path(), manifest)?;
-        if plugin_name != plugin_id.plugin_name {
-            return Err(PluginStoreError::Invalid(format!(
-                "plugin.json name `{plugin_name}` does not match marketplace plugin name `{}`",
-                plugin_id.plugin_name
-            )));
-        }
-        validate_plugin_version_segment(&plugin_version).map_err(PluginStoreError::Invalid)?;
-        let installed_path = self.plugin_root(&plugin_id, &plugin_version);
-        replace_plugin_root_atomically(
-            source_path.as_path(),
-            self.plugin_base_root(&plugin_id).as_path(),
-            &plugin_version,
-            manifest,
-        )?;
-        self.remove_remote_plugin_install_metadata(&plugin_id)?;
-
-        Ok(PluginInstallResult {
-            plugin_id,
-            plugin_version,
-            installed_path,
-        })
-    }
-
-    pub fn uninstall(&self, plugin_id: &PluginId) -> Result<(), PluginStoreError> {
-        remove_existing_target(self.plugin_base_root(plugin_id).as_path())
-    }
-
-    fn remote_plugin_install_metadata_path(&self, plugin_id: &PluginId) -> AbsolutePathBuf {
-        self.plugin_base_root(plugin_id)
-            .join(REMOTE_PLUGIN_INSTALL_METADATA_FILE)
-    }
-
-    fn remove_remote_plugin_install_metadata(
-        &self,
-        plugin_id: &PluginId,
-    ) -> Result<(), PluginStoreError> {
-        let path = self.remote_plugin_install_metadata_path(plugin_id);
-        match fs::remove_file(path.as_path()) {
-            Ok(()) => Ok(()),
-            Err(err) if err.kind() == io::ErrorKind::NotFound => Ok(()),
-            Err(err) => Err(PluginStoreError::io(
-                "failed to remove remote plugin install metadata",
-                err,
-            )),
-        }
-    }
-}
-
-#[derive(Debug, thiserror::Error)]
-pub enum PluginStoreError {
-    #[error("{context}: {source}")]
-    Io {
-        context: &'static str,
-        #[source]
-        source: io::Error,
-    },
-
-    #[error("{0}")]
-    Invalid(String),
-}
-
-impl PluginStoreError {
-    fn io(context: &'static str, source: io::Error) -> Self {
-        Self::Io { context, source }
-    }
-
-    pub(crate) fn sub_error_type(&self) -> Option<String> {
-        match self {
-            Self::Io { context, .. } => Some(error_context_sub_error_type(context)),
-            Self::Invalid(_) => None,
-        }
-    }
-}
-
-pub(crate) fn error_context_sub_error_type(context: &str) -> String {
-    context.to_ascii_lowercase().replace(' ', "_")
-}
-
-pub fn plugin_version_for_source(source_path: &Path) -> Result<String, PluginStoreError> {
-    plugin_version_for_install_manifest(source_path, InstallManifest::OnDisk)
-}
-
-pub(crate) fn plugin_version_for_source_with_fallback_manifest(
-    source_path: &Path,
-    manifest_contents: &str,
-) -> Result<String, PluginStoreError> {
-    let manifest =
-        resolve_install_manifest(source_path, InstallManifest::Fallback(manifest_contents));
-    plugin_version_for_install_manifest(source_path, manifest)
-}
-
-fn resolve_install_manifest<'a>(
-    source_path: &Path,
-    manifest: InstallManifest<'a>,
-) -> InstallManifest<'a> {
-    // A real plugin manifest always wins. The fallback only fills the gap for marketplace
-    // sources that cannot be changed in place because they may be user-owned directories.
-    match manifest {
-        InstallManifest::Fallback(_) if find_plugin_manifest_path(source_path).is_some() => {
-            InstallManifest::OnDisk
-        }
-        manifest => manifest,
-    }
-}
-
-fn plugin_version_for_install_manifest(
-    source_path: &Path,
-    manifest: InstallManifest<'_>,
-) -> Result<String, PluginStoreError> {
-    let (plugin_version, is_agent_plugin) =
-        plugin_manifest_version_for_source(source_path, manifest)?;
-    let plugin_version = plugin_version.unwrap_or_else(|| {
-        if is_agent_plugin {
-            DEFAULT_AGENT_PLUGIN_VERSION.to_string()
-        } else {
-            DEFAULT_PLUGIN_VERSION.to_string()
-        }
-    });
-    match validate_plugin_version_segment(&plugin_version) {
-        Ok(()) => Ok(plugin_version),
-        Err(_) if is_agent_plugin => {
-            let digest = Sha256::digest(plugin_version.as_bytes());
-            Ok(format!(
-                "agent-plugins-{}",
-                hex_prefix(&digest, /*count*/ 12)
-            ))
-        }
-        Err(message) => Err(PluginStoreError::Invalid(message)),
-    }
-}
-
-fn hex_prefix(bytes: &[u8], count: usize) -> String {
-    const HEX: &[u8; 16] = b"0123456789abcdef";
-    let mut output = String::with_capacity(count.saturating_mul(2));
-    for byte in bytes.iter().take(count) {
-        output.push(HEX[usize::from(byte >> 4)] as char);
-        output.push(HEX[usize::from(byte & 0x0f)] as char);
-    }
-    output
-}
-
-pub fn validate_plugin_version_segment(plugin_version: &str) -> Result<(), String> {
-    codex_core_plugin_common::installed::validate_plugin_version_segment(plugin_version)
-}
-
-fn plugin_manifest_for_source(
-    source_path: &Path,
-    manifest: InstallManifest<'_>,
-) -> Result<PluginManifest, PluginStoreError> {
-    match manifest {
-        InstallManifest::OnDisk => load_plugin_manifest(source_path)
-            .ok_or_else(|| PluginStoreError::Invalid("missing or invalid plugin.json".to_string())),
-        InstallManifest::Fallback(contents) => parse_plugin_manifest(
-            source_path,
-            &source_path.join(".codex-plugin/plugin.json"),
-            contents,
-        )
-        .map_err(|err| PluginStoreError::Invalid(format!("failed to parse plugin.json: {err}"))),
-    }
-}
-
-#[derive(Debug, Deserialize)]
-#[serde(rename_all = "camelCase")]
-struct RawPluginManifestVersion {
-    #[serde(default)]
-    version: Option<JsonValue>,
-}
-
-fn plugin_manifest_version_for_source(
-    source_path: &Path,
-    manifest: InstallManifest<'_>,
-) -> Result<(Option<String>, bool), PluginStoreError> {
-    let contents = match manifest {
-        InstallManifest::OnDisk => {
-            let manifest_path = find_plugin_manifest_path(source_path)
-                .ok_or_else(|| PluginStoreError::Invalid("missing plugin.json".to_string()))?;
-            fs::read_to_string(&manifest_path)
-                .map_err(|err| PluginStoreError::io("failed to read plugin.json", err))?
-        }
-        InstallManifest::Fallback(contents) => contents.to_string(),
-    };
-    let is_agent_plugin =
-        agent_plugin_schema_status(&contents) == AgentPluginSchemaStatus::Supported;
-    let manifest: RawPluginManifestVersion = serde_json::from_str(&contents)
-        .map_err(|err| PluginStoreError::Invalid(format!("failed to parse plugin.json: {err}")))?;
-    let Some(version) = manifest.version else {
-        return Ok((None, is_agent_plugin));
-    };
-    let Some(version) = version.as_str() else {
-        return Err(PluginStoreError::Invalid(
-            "invalid plugin version in plugin.json: expected string".to_string(),
-        ));
-    };
-    if is_agent_plugin {
-        let version = version.trim();
-        return Ok(((!version.is_empty()).then(|| version.to_string()), true));
-    }
-    let version = version.trim();
-    if version.is_empty() {
-        return Err(PluginStoreError::Invalid(
-            "invalid plugin version in plugin.json: must not be blank".to_string(),
-        ));
-    }
-    Ok((Some(version.to_string()), false))
-}
-
-fn plugin_name_for_source(
-    source_path: &Path,
-    manifest: InstallManifest<'_>,
-) -> Result<String, PluginStoreError> {
-    let manifest = plugin_manifest_for_source(source_path, manifest)?;
-
-    let plugin_name = manifest.name;
-    validate_plugin_segment(&plugin_name, "plugin name")
-        .map_err(PluginStoreError::Invalid)
-        .map(|_| plugin_name)
-}
-
-fn remove_existing_target(path: &Path) -> Result<(), PluginStoreError> {
-    if !path.exists() {
-        return Ok(());
-    }
-
-    if path.is_dir() {
-        fs::remove_dir_all(path).map_err(|err| {
-            PluginStoreError::io("failed to remove existing plugin cache entry", err)
-        })
-    } else {
-        fs::remove_file(path).map_err(|err| {
-            PluginStoreError::io("failed to remove existing plugin cache entry", err)
-        })
-    }
-}
-
-fn replace_plugin_root_atomically(
-    source: &Path,
-    target_root: &Path,
-    plugin_version: &str,
-    manifest: InstallManifest<'_>,
-) -> Result<(), PluginStoreError> {
-    let Some(parent) = target_root.parent() else {
-        return Err(PluginStoreError::Invalid(format!(
-            "plugin cache path has no parent: {}",
-            target_root.display()
-        )));
-    };
-
-    fs::create_dir_all(parent)
-        .map_err(|err| PluginStoreError::io("failed to create plugin cache directory", err))?;
-
-    let Some(plugin_dir_name) = target_root.file_name() else {
-        return Err(PluginStoreError::Invalid(format!(
-            "plugin cache path has no directory name: {}",
-            target_root.display()
-        )));
-    };
-    let staged_dir = tempfile::Builder::new()
-        .prefix("plugin-install-")
-        .tempdir_in(parent)
-        .map_err(|err| {
-            PluginStoreError::io("failed to create temporary plugin cache directory", err)
-        })?;
-    let staged_root = staged_dir.path().join(plugin_dir_name);
-    let staged_version_root = staged_root.join(plugin_version);
-    let (source_manifest_relative_path, source_manifest_contents) = match manifest {
-        InstallManifest::OnDisk => {
-            let manifest_path = find_plugin_manifest_path(source)
-                .ok_or_else(|| PluginStoreError::Invalid("missing plugin.json".to_string()))?;
-            let relative_path = manifest_path
-                .strip_prefix(source)
-                .map_err(|_| {
-                    PluginStoreError::Invalid(
-                        "plugin manifest is outside the plugin source".to_string(),
-                    )
-                })?
-                .to_path_buf();
-            let contents = fs::read(&manifest_path)
-                .map_err(|err| PluginStoreError::io("failed to read plugin.json", err))?;
-            (relative_path, contents)
-        }
-        InstallManifest::Fallback(contents) => (
-            PathBuf::from(".codex-plugin/plugin.json"),
-            contents.as_bytes().to_vec(),
-        ),
-    };
-    copy_dir_recursive(source, &staged_version_root)?;
-    if let InstallManifest::Fallback(contents) = manifest {
-        // Inject the generated manifest into Store's existing atomic copy so install does not
-        // mutate the original source or require a second staging directory.
-        let manifest_path = staged_version_root.join(".codex-plugin/plugin.json");
-        let Some(manifest_parent) = manifest_path.parent() else {
-            return Err(PluginStoreError::Invalid(
-                "plugin manifest path has no parent".to_string(),
-            ));
-        };
-        fs::create_dir_all(manifest_parent).map_err(|err| {
-            PluginStoreError::io("failed to create plugin manifest directory", err)
-        })?;
-        fs::write(&manifest_path, contents)
-            .map_err(|err| PluginStoreError::io("failed to write fallback plugin manifest", err))?;
-    }
-    let staged_manifest_path =
-        find_plugin_manifest_path(&staged_version_root).ok_or_else(|| {
-            PluginStoreError::Invalid(
-                "plugin manifest is missing after installation staging".to_string(),
-            )
-        })?;
-    if staged_manifest_path != staged_version_root.join(&source_manifest_relative_path) {
-        return Err(PluginStoreError::Invalid(
-            "plugin manifest changed during installation staging".to_string(),
-        ));
-    }
-    let staged_manifest_contents = fs::read(&staged_manifest_path)
-        .map_err(|err| PluginStoreError::io("failed to read staged plugin.json", err))?;
-    if staged_manifest_contents != source_manifest_contents {
-        return Err(PluginStoreError::Invalid(
-            "plugin manifest contents changed during installation staging".to_string(),
-        ));
-    }
-    let is_agent_plugin = fs::read_to_string(staged_version_root.join("plugin.json"))
-        .ok()
-        .is_some_and(|contents| {
-            agent_plugin_schema_status(&contents) == AgentPluginSchemaStatus::Supported
-        });
-    if !is_agent_plugin && let Err(err) = migrate_plugin_commands(&staged_version_root) {
-        tracing::warn!(%err, "failed to migrate plugin commands into skills");
-    }
-
-    let target_version_root = target_root.join(plugin_version);
-    if target_root.exists() && !target_version_root.exists() {
-        fs::rename(&staged_version_root, &target_version_root).map_err(|err| {
-            PluginStoreError::io("failed to activate updated plugin cache version", err)
-        })?;
-        remove_old_plugin_versions(target_root, plugin_version)?;
-        return Ok(());
-    }
-
-    if target_root.exists() {
-        let backup_dir = tempfile::Builder::new()
-            .prefix("plugin-backup-")
-            .tempdir_in(parent)
-            .map_err(|err| {
-                PluginStoreError::io("failed to create plugin cache backup directory", err)
-            })?;
-        let backup_root = backup_dir.path().join(plugin_dir_name);
-        fs::rename(target_root, &backup_root)
-            .map_err(|err| PluginStoreError::io("failed to back up plugin cache entry", err))?;
-
-        if let Err(err) = fs::rename(&staged_root, target_root) {
-            let rollback_result = fs::rename(&backup_root, target_root);
-            return match rollback_result {
-                Ok(()) => Err(PluginStoreError::io(
-                    "failed to activate updated plugin cache entry",
-                    err,
-                )),
-                Err(rollback_err) => {
-                    let backup_path = backup_dir.keep().join(plugin_dir_name);
-                    Err(PluginStoreError::Invalid(format!(
-                        "failed to activate updated plugin cache entry at {}: {err}; failed to restore previous cache entry (left at {}): {rollback_err}",
-                        target_root.display(),
-                        backup_path.display()
-                    )))
-                }
-            };
-        }
-    } else {
-        fs::rename(&staged_root, target_root)
-            .map_err(|err| PluginStoreError::io("failed to activate plugin cache entry", err))?;
-    }
-
-    Ok(())
-}
-
-fn remove_old_plugin_versions(
-    target_root: &Path,
-    plugin_version: &str,
-) -> Result<(), PluginStoreError> {
-    let Ok(entries) = fs::read_dir(target_root) else {
-        return Ok(());
-    };
-
-    for entry in entries.filter_map(Result::ok) {
-        let Ok(file_type) = entry.file_type() else {
-            continue;
-        };
-        if !file_type.is_dir() {
-            continue;
-        }
-        let Ok(version) = entry.file_name().into_string() else {
-            continue;
-        };
-        if version == plugin_version || validate_plugin_version_segment(&version).is_err() {
-            continue;
-        }
-
-        if fs::remove_dir_all(entry.path()).is_err()
-            && old_plugin_version_would_stay_active(&version, plugin_version)
-        {
-            return Err(PluginStoreError::Invalid(format!(
-                "failed to activate updated plugin cache version `{plugin_version}` while `{version}` remains active"
-            )));
-        }
-    }
-
-    Ok(())
-}
-
-fn old_plugin_version_would_stay_active(old_version: &str, new_version: &str) -> bool {
-    old_version == DEFAULT_PLUGIN_VERSION
-        || compare_plugin_versions(old_version, new_version).is_gt()
-}
-
-fn compare_plugin_versions(left: &str, right: &str) -> Ordering {
-    codex_core_plugin_common::installed::compare_plugin_versions(left, right)
-}
-
-fn copy_dir_recursive(source: &Path, target: &Path) -> Result<(), PluginStoreError> {
-    fs::create_dir_all(target)
-        .map_err(|err| PluginStoreError::io("failed to create plugin target directory", err))?;
-
-    for entry in fs::read_dir(source)
-        .map_err(|err| PluginStoreError::io("failed to read plugin source directory", err))?
-    {
-        let entry =
-            entry.map_err(|err| PluginStoreError::io("failed to enumerate plugin source", err))?;
-        let source_path = entry.path();
-        let target_path = target.join(entry.file_name());
-        let file_type = entry
-            .file_type()
-            .map_err(|err| PluginStoreError::io("failed to inspect plugin source entry", err))?;
-
-        if file_type.is_dir() {
-            copy_dir_recursive(&source_path, &target_path)?;
-        } else if file_type.is_file() {
-            fs::copy(&source_path, &target_path)
-                .map_err(|err| PluginStoreError::io("failed to copy plugin file", err))?;
-        }
-    }
-
-    Ok(())
-}
-
-#[cfg(test)]
-#[path = "store_tests.rs"]
-mod tests;
```

### codex-rs/core/config.schema.json — schema

```diff
--- rust-v0.177.4/codex-rs/core/config.schema.json
+++ rust-v0.178.0/codex-rs/core/config.schema.json
@@ -87,10 +87,10 @@
       "type": "string"
     },
     "AltScreenMode": {
-      "description": "Controls whether the TUI uses the terminal's alternate screen buffer.\n\n- `auto` (default): Use alternate screen mode. - `always`: Always use alternate screen mode. - `never`: Never use alternate screen mode. Runs in inline mode, preserving scrollback.\n\nThe CLI flag `--no-alt-screen` can override this setting at runtime.",
+      "description": "Controls whether the TUI uses the terminal's alternate screen buffer.\n\n- `auto` (default): Use the alternate screen unless the SSH terminal needs native scrollback for text selection and copying. - `always`: Always use alternate screen mode. - `never`: Never use alternate screen mode. Runs in inline mode, preserving scrollback.\n\nThe CLI flag `--no-alt-screen` can override this setting at runtime.",
       "oneOf": [
         {
-          "description": "Use alternate screen mode.",
+          "description": "Use the alternate screen unless the SSH terminal needs native scrollback for text selection and copying.",
           "enum": [
             "auto"
           ],
@@ -907,6 +907,9 @@
             "catalog_apps_instructions": {
               "type": "boolean"
             },
+            "chatgpt_account_switching": {
+              "type": "boolean"
+            },
             "chronicle": {
               "type": "boolean"
             },
@@ -1168,6 +1171,9 @@
             "hooks": {
               "type": "boolean"
             },
+            "host_skills_read": {
+              "type": "boolean"
+            },
             "image_detail_original": {
               "type": "boolean"
             },
@@ -1312,6 +1318,9 @@
             "output_token_replay": {
               "type": "boolean"
             },
+            "pathless_host_skills": {
+              "type": "boolean"
+            },
             "per_environment_context": {
               "type": "boolean"
             },
@@ -1343,6 +1352,9 @@
               "type": "boolean"
             },
             "prefer_mxc": {
+              "type": "boolean"
+            },
+            "prefer_search_mcp": {
               "type": "boolean"
             },
             "prevent_idle_sleep": {
@@ -1403,6 +1415,9 @@
               "type": "boolean"
             },
             "retain_client_tool_outputs": {
+              "type": "boolean"
+            },
+            "reuse_executor_config_for_mcp": {
               "type": "boolean"
             },
             "rollout_budget": {
@@ -2189,6 +2204,14 @@
                 "name": "Authorization",
                 "scheme": "Bearer"
               }
+            },
+            "openai_delivery": {
+              "allOf": [
+                {
+                  "$ref": "#/definitions/OpenAiDelivery"
+                }
+              ],
+              "description": "Custom header for the model provider's selected credential when the gateway uses Authorization."
             }
           },
           "required": [
@@ -2277,6 +2300,14 @@
         "device_authorization_url": {
           "description": "Optional device endpoint used when the terminal cannot open a browser for gateway sign-in.",
           "type": "string"
+        },
+        "openai_delivery": {
+          "allOf": [
+            {
+              "$ref": "#/definitions/OpenAiDelivery"
+            }
+          ],
+          "description": "Custom header for the model provider's selected credential when the gateway uses Authorization."
         },
         "redirect_port": {
           "format": "uint16",
@@ -2420,14 +2451,14 @@
           "description": "Deprecated and ignored; asynchronous classification always uses conversations."
         },
         "async_elastic_budgeting": {
-          "description": "Enable elastic allocation for asynchronous Guardian requests. Defaults to false.",
+          "description": "Use the shared elastic limits for asynchronous scoring. Defaults to false.",
           "type": "boolean"
         },
         "async_elastic_sections": {
           "additionalProperties": {
             "$ref": "#/definitions/GuardianElasticSectionConfigToml"
           },
-          "description": "Section limits validated when asynchronous elastic budgeting is enabled.",
+          "description": "Deprecated and ignored. Use `sync_elastic_sections` with an explicit `sync_elastic_budgeting` setting.",
           "type": "object"
         },
         "classifier_instructions": {
@@ -2490,7 +2521,7 @@
           "additionalProperties": {
             "$ref": "#/definitions/GuardianElasticSectionConfigToml"
           },
-          "description": "Named section limits, decoded and validated by Guardian when the switch is enabled.",
+          "description": "Section limits shared by synchronous review and asynchronous scoring.",
           "type": "object"
         },
         "thread_context": {
@@ -2768,6 +2799,10 @@
               "default": null,
               "type": "string"
             },
+            "includeWorkspaceRoots": {
+              "description": "Include `workspace_roots` in PreToolUse, PostToolUse, Stop and SubagentStop input. Defaults to the legacy payload. Opted-in handlers receive an array, including `[]`. Older hosts may ignore this flag; roots-dependent hooks must check input presence.",
+              "type": "boolean"
+            },
             "onFailure": {
               "allOf": [
                 {
@@ -2807,6 +2842,10 @@
               "maximum": 10000.0,
               "minimum": 1.0,
               "type": "integer"
+            },
+            "includeWorkspaceRoots": {
+              "description": "Include `workspace_roots` in PreToolUse, PostToolUse, Stop and SubagentStop input. Defaults to the legacy payload. Opted-in handlers receive an array, including `[]`. Older hosts may ignore this flag; roots-dependent hooks must check input presence.",
+              "type": "boolean"
             },
             "input": {
               "additionalProperties": true,
@@ -4224,6 +4263,30 @@
         }
       ]
     },
+    "OpenAiDelivery": {
+      "description": "How to forward the model provider's selected credential to the gateway.",
+      "oneOf": [
+        {
+          "additionalProperties": false,
+          "properties": {
+            "kind": {
+              "enum": [
+                "header"
+              ],
+              "type": "string"
+            },
+            "name": {
+              "type": "string"
+            }
+          },
+          "required": [
+            "kind",
+            "name"
+          ],
+          "type": "object"
+        }
+      ]
+    },
     "OrchestratorToml": {
       "additionalProperties": false,
       "description": "Orchestrator-owned feature settings.",
@@ -5302,6 +5365,15 @@
       },
       "type": "object"
     },
+    "SkillCatalogLayout": {
+      "description": "How skills are presented in the model-visible catalog.",
+      "enum": [
+        "legacy",
+        "descriptions",
+        "descriptions_and_names"
+      ],
+      "type": "string"
+    },
     "SkillConfig": {
       "additionalProperties": false,
       "properties": {
@@ -5331,6 +5403,14 @@
       "properties": {
         "bundled": {
           "$ref": "#/definitions/BundledSkillsConfig"
+        },
+        "catalog_layout": {
+          "allOf": [
+            {
+              "$ref": "#/definitions/SkillCatalogLayout"
+            }
+          ],
+          "description": "Override the model's skills catalog layout. Defaults to legacy if neither specifies a layout."
         },
         "config": {
           "items": {
@@ -5652,7 +5732,7 @@
             }
           ],
           "default": "auto",
-          "description": "Controls whether the TUI uses the terminal's alternate screen buffer.\n\n- `auto` (default): Use alternate screen. - `always`: Always use alternate screen. - `never`: Never use alternate screen (inline mode only, preserves scrollback)."
+          "description": "Controls whether the TUI uses the terminal's alternate screen buffer.\n\n- `auto` (default): Use the alternate screen unless the SSH terminal needs native scrollback for text selection and copying. - `always`: Always use alternate screen. - `never`: Never use alternate screen (inline mode only, preserves scrollback)."
         },
         "animations": {
           "default": true,
@@ -8509,6 +8589,9 @@
         "catalog_apps_instructions": {
           "type": "boolean"
         },
+        "chatgpt_account_switching": {
+          "type": "boolean"
+        },
         "chronicle": {
           "type": "boolean"
         },
@@ -8770,6 +8853,9 @@
         "hooks": {
           "type": "boolean"
         },
+        "host_skills_read": {
+          "type": "boolean"
+        },
         "image_detail_original": {
           "type": "boolean"
         },
@@ -8914,6 +9000,9 @@
         "output_token_replay": {
           "type": "boolean"
         },
+        "pathless_host_skills": {
+          "type": "boolean"
+        },
         "per_environment_context": {
           "type": "boolean"
         },
@@ -8945,6 +9034,9 @@
           "type": "boolean"
         },
         "prefer_mxc": {
+          "type": "boolean"
+        },
+        "prefer_search_mcp": {
           "type": "boolean"
         },
         "prevent_idle_sleep": {
@@ -9005,6 +9097,9 @@
           "type": "boolean"
         },
         "retain_client_tool_outputs": {
+          "type": "boolean"
+        },
+        "reuse_executor_config_for_mcp": {
           "type": "boolean"
         },
         "rollout_budget": {
@@ -9661,7 +9756,7 @@
       "type": "boolean"
     },
     "thread_unload_delay_secs": {
-      "description": "Seconds a thread must have no subscribers and no activity before app-server unloads it. Defaults to 60 (1 minute); zero unloads immediately. Resolved when each thread is loaded; request config overrides apply per thread.",
+      "description": "Seconds app-server waits to unload an idle thread after its last subscriber leaves. Automatic progress subscriptions alone do not keep a reloadable child loaded once its owner leaves. The delay restarts when the last observer leaves. Unloading releases the thread's MCP connections. State held only by an MCP server can be lost when its last connection closes. Defaults to 60 seconds. Zero unloads immediately. Resolved per thread at load time.",
       "format": "uint64",
       "minimum": 0.0,
       "type": "integer"
```

### codex-rs/core/src/mcp_tool_call.rs — apps-server-approval

```diff
--- rust-v0.177.4/codex-rs/core/src/mcp_tool_call.rs
+++ rust-v0.178.0/codex-rs/core/src/mcp_tool_call.rs
@@ -2357,7 +2345,8 @@
     {
         return None;
     }
-    let mode = if call.server_name() == CODEX_APPS_MCP_SERVER_NAME {
+    let is_app = call.server_name() == CODEX_APPS_MCP_SERVER_NAME;
+    let mode = if is_app {
         let policy = app_tool_policy(call.config(), metadata, call.tool_info().tool.name.as_ref());
         if !policy.enabled {
             return None;
```

### codex-rs/exec-server/src/local_file_system.rs — skill-file-links, skill-listing

```diff
--- rust-v0.177.4/codex-rs/exec-server/src/local_file_system.rs
+++ rust-v0.178.0/codex-rs/exec-server/src/local_file_system.rs
@@ -614,17 +688,6 @@
                         }
                         continue;
                     }
-                };
-                if is_symlink && (!options.follow_directory_symlinks || !metadata.is_dir()) {
-                    continue;
-                }
-
-                let kind = if metadata.is_dir() {
-                    WalkEntryKind::Directory
-                } else if metadata.is_file() {
-                    WalkEntryKind::File
-                } else {
-                    continue;
                 };
                 if !reserve_walk_response_bytes(
                     &mut outcome,
@@ -639,7 +702,7 @@
                 });
 
                 if kind == WalkEntryKind::Directory && depth < options.max_depth {
-                    if options.prune_hidden_directories && file_name.starts_with('.') {
+                    if options.prune_hidden_directories && entry.file_name.starts_with('.') {
                         continue;
                     }
                     let directory_identity = if options.follow_directory_symlinks {
```

### codex-rs/ext/skills/src/loader/discovery.rs — skill-discovery, skill-walk

```diff
--- rust-v0.177.4/codex-rs/ext/skills/src/loader/discovery.rs
+++ rust-v0.178.0/codex-rs/ext/skills/src/loader/discovery.rs
@@ -64,24 +55,23 @@
         warnings: Vec::new(),
         error: None,
     };
+    let skip_hidden = layout != SkillDiscoveryLayout::Environment;
     let walk = match file_system
         .walk(
             root,
             WalkOptions {
-                max_depth: match options.mode {
-                    SkillDiscoveryMode::Recursive => MAX_SCAN_DEPTH,
-                    SkillDiscoveryMode::DirectChildren => 2,
+                max_depth: match layout {
+                    SkillDiscoveryLayout::Host | SkillDiscoveryLayout::Environment => {
+                        MAX_SCAN_DEPTH
+                    }
+                    SkillDiscoveryLayout::AgentPlugin => 2,
+                    // Bundled skills have a fixed layout. Probe agents/openai.yaml directly.
+                    SkillDiscoveryLayout::System => 1,
                 },
                 max_directories: MAX_SKILLS_DIRS_PER_ROOT,
                 max_entries: MAX_SKILLS_ENTRIES_PER_ROOT,
-                follow_directory_symlinks: matches!(
-                    options.directory_symlinks,
-                    DirectorySymlinkPolicy::Follow
-                ),
-                prune_hidden_directories: matches!(
-                    options.hidden_directories,
-                    HiddenDirectoryPolicy::Skip
-                ),
+                follow_directory_symlinks: layout != SkillDiscoveryLayout::System,
+                prune_hidden_directories: skip_hidden,
             },
         )
         .await
@@ -147,7 +140,7 @@
             WalkEntryKind::File => {
                 file_paths.insert(entry.path.clone());
                 if entry.path.basename().as_deref() == Some(SKILLS_FILENAME)
-                    && (options.mode == SkillDiscoveryMode::Recursive
+                    && (!direct_children
                         || entry
                             .path
                             .parent()
```

### codex-rs/ext/skills/src/loader/host.rs — skill-hidden, skill-links

```diff
--- rust-v0.177.4/codex-rs/ext/skills/src/loader/host.rs
+++ rust-v0.178.0/codex-rs/ext/skills/src/loader/host.rs
@@ -158,9 +156,10 @@
         None => None,
     };
     let discovery_mode = skill_root.discovery_mode();
-    let directory_symlinks = match skill_root.scope {
-        SkillScope::User | SkillScope::Repo | SkillScope::Admin => DirectorySymlinkPolicy::Follow,
-        SkillScope::System => DirectorySymlinkPolicy::Ignore,
+    let layout = match (skill_root.scope, discovery_mode) {
+        (SkillScope::System, _) => SkillDiscoveryLayout::System,
+        (_, SkillDiscoveryMode::DirectChildren) => SkillDiscoveryLayout::AgentPlugin,
+        (_, SkillDiscoveryMode::Recursive) => SkillDiscoveryLayout::Host,
     };
     let SkillDiscovery {
         skills,
@@ -168,16 +167,7 @@
         mut namespace_roots,
         warnings,
         error,
-    } = discover_skills(
-        file_system,
-        &PathUri::from_abs_path(root),
-        SkillDiscoveryOptions {
-            directory_symlinks,
-            hidden_directories: HiddenDirectoryPolicy::Skip,
-            mode: discovery_mode,
-        },
-    )
-    .await;
+    } = discover_skills(file_system, &PathUri::from_abs_path(root), layout).await;
     for warning in warnings {
         error!("{warning}");
     }
```

### codex-rs/hooks/src/engine/discovery.rs — hook-mcp-tool, hooks

```diff
--- rust-v0.177.4/codex-rs/hooks/src/engine/discovery.rs
+++ rust-v0.178.0/codex-rs/hooks/src/engine/discovery.rs
@@ -691,6 +691,7 @@
                     r#async,
                     status_message,
                     on_failure,
+                    include_workspace_roots,
                     additional_context_limit,
                 } => {
                     let command = if cfg!(windows) {
@@ -733,6 +734,7 @@
                         r#async,
                         status_message: status_message.clone(),
                         on_failure,
+                        include_workspace_roots,
                         additional_context_limit: additional_context_limit
                             .filter(|limit| *limit != DEFAULT_HOOK_OUTPUT_TOKEN_LIMIT),
                     };
@@ -758,6 +760,7 @@
                     timeout_sec,
                     status_message,
                     on_failure,
+                    include_workspace_roots,
                     additional_context_limit,
                 } => {
                     if event_name == HookEventName::SessionEnd {
@@ -801,6 +804,7 @@
                         timeout_sec: Some(timeout_sec),
                         status_message: status_message.clone(),
                         on_failure,
+                        include_workspace_roots,
                         additional_context_limit: additional_context_limit
                             .filter(|limit| *limit != DEFAULT_HOOK_OUTPUT_TOKEN_LIMIT),
                     };
@@ -969,6 +973,17 @@
                     timeout_sec,
                     status_message,
                     on_failure: on_failure.unwrap_or_default(),
+                    include_workspace_roots: match config {
+                        HookHandlerConfig::Command {
+                            include_workspace_roots,
+                            ..
+                        }
+                        | HookHandlerConfig::McpTool {
+                            include_workspace_roots,
+                            ..
+                        } => include_workspace_roots,
+                        HookHandlerConfig::Prompt {} | HookHandlerConfig::Agent {} => false,
+                    },
                     additional_context_limit: AdditionalContextLimit::from_config(
                         additional_context_limit,
                     ),
@@ -1263,6 +1278,7 @@
                 r#async: false,
                 status_message: None,
                 on_failure: None,
+                include_workspace_roots: false,
                 additional_context_limit: None,
             }],
         }
@@ -1280,6 +1296,7 @@
                 r#async: false,
                 status_message: None,
                 on_failure: None,
+                include_workspace_roots: false,
                 additional_context_limit: Some(additional_context_limit),
             }],
         }
@@ -1315,6 +1332,7 @@
                     timeout_sec: Some(30),
                     status_message: Some("Scanning file".to_string()),
                     on_failure: None,
+                    include_workspace_roots: false,
                     additional_context_limit: None,
                 }],
             }],
@@ -1358,6 +1376,7 @@
                     timeout_sec: None,
                     status_message: None,
                     on_failure: None,
+                    include_workspace_roots: false,
                     additional_context_limit: None,
                 }],
             }],
@@ -1400,6 +1419,7 @@
                         timeout_sec: None,
                         status_message: None,
                         on_failure: None,
+                        include_workspace_roots: false,
                         additional_context_limit: None,
                     },
                     HookHandlerConfig::McpTool {
@@ -1409,6 +1429,7 @@
                         timeout_sec: Some(600),
                         status_message: None,
                         on_failure: None,
+                        include_workspace_roots: false,
                         additional_context_limit: None,
                     },
                 ],
@@ -1511,6 +1532,54 @@
             );
             assert_ne!(entries[0].current_hash, entries[2].current_hash);
             assert_ne!(entries[1].current_hash, entries[2].current_hash);
+        }
+    }
+
+    #[test]
+    fn workspace_roots_opt_in_is_normalized_and_hashed() {
+        for mut hook in [
+            serde_json::json!({"type": "command", "command": "echo hello"}),
+            serde_json::json!({"type": "mcp_tool", "server": "scanner", "tool": "check"}),
+        ] {
+            let source_path = source_path();
+            let hook_states = std::collections::HashMap::new();
+            let mut handlers = Vec::new();
+            let mut entries = Vec::new();
+            let mut warnings = Vec::new();
+            let mut display_order = 0;
+            for include in [None, Some(false), Some(true)] {
+                if let Some(include) = include {
+                    hook["includeWorkspaceRoots"] = serde_json::json!(include);
+                }
+                let config: HookHandlerConfig = serde_json::from_value(hook.clone()).expect("hook");
+                let serialized = serde_json::to_value(&config).expect("serialize hook");
+                assert_eq!(
+                    serialized.get("includeWorkspaceRoots"),
+                    (include == Some(true)).then_some(&serde_json::Value::Bool(true))
+                );
+                append_matcher_groups(
+                    &mut handlers,
+                    &mut entries,
+                    &mut warnings,
+                    &mut display_order,
+                    &mut hook_handler_source(&source_path, &hook_states),
+                    HookEventName::PreToolUse,
+                    vec![MatcherGroup {
+                        matcher: None,
+                        hooks: vec![config],
+                    }],
+                );
+            }
+            assert!(warnings.is_empty());
+            assert_eq!(
+                handlers
+                    .iter()
+                    .map(|handler| handler.include_workspace_roots)
+                    .collect::<Vec<_>>(),
+                vec![false, false, true]
+            );
+            assert_eq!(entries[0].current_hash, entries[1].current_hash);
+            assert_ne!(entries[0].current_hash, entries[2].current_hash);
         }
     }
 
@@ -1651,6 +1720,7 @@
                 timeout_sec: 600,
                 status_message: None,
                 on_failure: Default::default(),
+                include_workspace_roots: false,
                 additional_context_limit: Default::default(),
                 source_path: source_path.clone().into(),
                 source: hook_source(),
@@ -1693,6 +1763,7 @@
                 timeout_sec: 600,
                 status_message: None,
                 on_failure: Default::default(),
+                include_workspace_roots: false,
                 additional_context_limit: Default::default(),
                 source_path: source_path.clone().into(),
                 source: hook_source(),
@@ -1732,6 +1803,7 @@
                         r#async: false,
                         status_message: None,
                         on_failure: None,
+                        include_workspace_roots: false,
                         additional_context_limit: None,
                     },
                     HookHandlerConfig::Command {
@@ -1741,6 +1813,7 @@
                         r#async: true,
                         status_message: None,
                         on_failure: None,
+                        include_workspace_roots: false,
                         additional_context_limit: None,
                     },
                 ],
@@ -1824,6 +1897,7 @@
                     r#async: true,
                     status_message: None,
                     on_failure: None,
+                    include_workspace_roots: false,
                     additional_context_limit: None,
                 }],
             }],
@@ -2016,6 +2090,7 @@
                         r#async: false,
                         status_message: None,
                         on_failure: None,
+                        include_workspace_roots: false,
                         additional_context_limit: None,
                     }],
                 }],
@@ -2048,6 +2123,7 @@
                     r#async: false,
                     status_message: None,
                     on_failure: None,
+                    include_workspace_roots: false,
                     additional_context_limit: None,
                 }],
             }],
```

### codex-rs/model-provider-info/src/gateway_oauth.rs — gateway-export

```diff
--- rust-v0.177.4/codex-rs/model-provider-info/src/gateway_oauth.rs
+++ rust-v0.178.0/codex-rs/model-provider-info/src/gateway_oauth.rs
@@ -42,6 +42,9 @@
         credential_export: CredentialExportConfig,
         #[serde(default)]
         delivery: GatewayOAuthDelivery,
+        /// Custom header for the model provider's selected credential when the gateway uses Authorization.
+        #[serde(skip_serializing_if = "Option::is_none")]
+        openai_delivery: Option<Box<OpenAiDelivery>>,
     },
 }
```

### codex-rs/protocol/src/hooks.rs — hook-handlers, hook-on-failure-command, hook-on-failure-mcp

```diff
--- rust-v0.177.4/codex-rs/protocol/src/hooks.rs
+++ rust-v0.178.0/codex-rs/protocol/src/hooks.rs
@@ -165,6 +165,15 @@
         /// Defaults to continue; block applies the event's blocking behavior on failure.
         #[serde(default, rename = "onFailure", skip_serializing_if = "Option::is_none")]
         on_failure: Option<HookFailurePolicy>,
+        /// Include `workspace_roots` in PreToolUse, PostToolUse, Stop and SubagentStop input.
+        /// Defaults to the legacy payload. Opted-in handlers receive an array, including `[]`.
+        /// Older hosts may ignore this flag; roots-dependent hooks must check input presence.
+        #[serde(
+            default,
+            rename = "includeWorkspaceRoots",
+            skip_serializing_if = "std::ops::Not::not"
+        )]
+        include_workspace_roots: bool,
         /// Approximate token threshold for spilling this hook's `additionalContext` to disk.
         /// Unset uses 2,500 tokens; `0` disables spilling for this hook. The threshold is
         /// evaluated against the original context; a spilled preview also includes recovery
@@ -190,6 +199,15 @@
         /// Defaults to continue; block applies the event's blocking behavior on failure.
         #[serde(default, rename = "onFailure", skip_serializing_if = "Option::is_none")]
         on_failure: Option<HookFailurePolicy>,
+        /// Include `workspace_roots` in PreToolUse, PostToolUse, Stop and SubagentStop input.
+        /// Defaults to the legacy payload. Opted-in handlers receive an array, including `[]`.
+        /// Older hosts may ignore this flag; roots-dependent hooks must check input presence.
+        #[serde(
+            default,
+            rename = "includeWorkspaceRoots",
+            skip_serializing_if = "std::ops::Not::not"
+        )]
+        include_workspace_roots: bool,
         /// Approximate token threshold for spilling plaintext `additionalContext` to disk.
         /// Defaults to 2,500. For MCP hooks, `0` and values above 10,000
         /// trigger a warning and use 10,000. Command hooks can disable spilling
```

### codex-rs/protocol/src/protocol.rs — approval, sandbox

```diff
--- rust-v0.177.4/codex-rs/protocol/src/protocol.rs
+++ rust-v0.178.0/codex-rs/protocol/src/protocol.rs
@@ -2096,6 +2096,7 @@
     ApiKeySpendLimitExceeded,
     ProjectSpendLimitExceeded,
     OrganizationSpendLimitExceeded,
+    GatewaySpendLimitExceeded,
     RateLimitExceeded,
     FlexUnavailable,
     ServerOverloaded,
@@ -2146,6 +2147,7 @@
                 | Self::ApiKeySpendLimitExceeded
                 | Self::ProjectSpendLimitExceeded
                 | Self::OrganizationSpendLimitExceeded
+                | Self::GatewaySpendLimitExceeded
         )
     }
 
@@ -2159,6 +2161,7 @@
             | Self::ApiKeySpendLimitExceeded
             | Self::ProjectSpendLimitExceeded
             | Self::OrganizationSpendLimitExceeded
+            | Self::GatewaySpendLimitExceeded
             | Self::RateLimitExceeded
             | Self::FlexUnavailable
             | Self::ServerOverloaded
@@ -2210,6 +2213,29 @@
     /// Whether Core received an incomplete-response error with usage.
     #[serde(default)]
     pub incomplete_error: bool,
+}
+
+/// Response-scoped duration aggregates computed by Rust Responses on local clocks.
+/// This boundary is upstream of ChatGPT delivery and is not an exact harness residual.
+#[derive(Debug, Clone, PartialEq, Deserialize, Serialize, TS, JsonSchema)]
+#[serde(rename_all = "camelCase")]
+pub struct EngineTiming {
+    pub version: u32,
+    pub complete: bool,
+    pub boundary: InferenceTimingBoundary,
+    #[serde(alias = "num_engine_calls")]
+    pub num_engine_calls: u32,
+    #[serde(alias = "engine_service_ttft_ms")]
+    pub engine_service_ttft_ms: Option<f64>,
+    #[serde(alias = "engine_service_sampling_ms")]
+    pub engine_service_sampling_ms: Option<f64>,
+}
+
+#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize, Serialize, TS, JsonSchema)]
+#[serde(rename_all = "snake_case")]
+pub enum InferenceTimingBoundary {
+    FirstOutputTextOrRefusal,
+    ResponseEnd,
 }
 
 /// Exact usage and metadata reported by one upstream Responses API completion.
```

### Configuration fields

[Schema at this release](https://github.com/openai/codex/blob/1009efd55b938f3e7c7e04d2ca19e4e54b2d389d/codex-rs/core/config.schema.json)

- Added: `features.chatgpt_account_switching`
- Changed: `features.guardianv2.async_elastic_budgeting`
- Changed: `features.guardianv2.async_elastic_sections`
- Changed: `features.guardianv2.sync_elastic_sections`
- Added: `features.host_skills_read`
- Added: `features.pathless_host_skills`
- Added: `features.prefer_search_mcp`
- Added: `features.reuse_executor_config_for_mcp`
- Changed: `hooks.Interrupt[].hooks[]`
- Added: `hooks.Interrupt[].hooks[].includeWorkspaceRoots`
- Changed: `hooks.PermissionRequest[].hooks[]`
- Added: `hooks.PermissionRequest[].hooks[].includeWorkspaceRoots`
- Changed: `hooks.PostCompact[].hooks[]`
- Added: `hooks.PostCompact[].hooks[].includeWorkspaceRoots`
- Changed: `hooks.PostModelRequest[].hooks[]`
- Added: `hooks.PostModelRequest[].hooks[].includeWorkspaceRoots`
- Changed: `hooks.PostToolUse[].hooks[]`
- Added: `hooks.PostToolUse[].hooks[].includeWorkspaceRoots`
- Changed: `hooks.PreCompact[].hooks[]`
- Added: `hooks.PreCompact[].hooks[].includeWorkspaceRoots`
- Changed: `hooks.PreModelRequest[].hooks[]`
- Added: `hooks.PreModelRequest[].hooks[].includeWorkspaceRoots`
- Changed: `hooks.PreToolUse[].hooks[]`
- Added: `hooks.PreToolUse[].hooks[].includeWorkspaceRoots`
- Changed: `hooks.SessionEnd[].hooks[]`
- Added: `hooks.SessionEnd[].hooks[].includeWorkspaceRoots`
- Changed: `hooks.SessionStart[].hooks[]`
- Added: `hooks.SessionStart[].hooks[].includeWorkspaceRoots`
- Changed: `hooks.Stop[].hooks[]`
- Added: `hooks.Stop[].hooks[].includeWorkspaceRoots`
- Changed: `hooks.SubagentStart[].hooks[]`
- Added: `hooks.SubagentStart[].hooks[].includeWorkspaceRoots`
- Changed: `hooks.SubagentStop[].hooks[]`
- Added: `hooks.SubagentStop[].hooks[].includeWorkspaceRoots`
- Changed: `hooks.UserPromptSubmit[].hooks[]`
- Added: `hooks.UserPromptSubmit[].hooks[].includeWorkspaceRoots`
- Changed: `model_providers.*.gateway_oauth`
- Added: `model_providers.*.gateway_oauth.openai_delivery`
- Added: `model_providers.*.gateway_oauth.openai_delivery.kind`
- Added: `model_providers.*.gateway_oauth.openai_delivery.name`
- Added: `profiles.*.features.chatgpt_account_switching`
- Changed: `profiles.*.features.guardianv2.async_elastic_budgeting`
- Changed: `profiles.*.features.guardianv2.async_elastic_sections`
- Changed: `profiles.*.features.guardianv2.sync_elastic_sections`
- Added: `profiles.*.features.host_skills_read`
- Added: `profiles.*.features.pathless_host_skills`
- Added: `profiles.*.features.prefer_search_mcp`
- Added: `profiles.*.features.reuse_executor_config_for_mcp`
- Added: `skills.catalog_layout`
- Changed: `thread_unload_delay_secs`
- Changed: `tui.alternate_screen`

## rust-v0.178.0 → rust-v0.179.0

Commit: `def35dcf1e9d26e96d542cbe87d9db15d088cb6b`

### codex-rs/codex-mcp/src/connection_manager.rs — mcp-enabled-servers

```diff
--- rust-v0.178.0/codex-rs/codex-mcp/src/connection_manager.rs
+++ rust-v0.179.0/codex-rs/codex-mcp/src/connection_manager.rs
@@ -531,6 +554,11 @@
             .into_iter()
             .filter(|(_, server)| server.enabled())
         {
+            let startup_retries = match servers.get(&server_key) {
+                Some(view) if view.retry_due() => view.connection.startup_retries.saturating_add(1),
+                _ if retry_only => continue,
+                _ => 0,
+            };
             let server =
                 server.with_read_only_mcp_tools(config.client.requires_read_only_mcp_tools);
             let registration = config.mcp_server_catalog.server(&server_key);
```

### codex-rs/config/src/mcp_requirements.rs — requirements-mcp-matcher

```diff
--- rust-v0.178.0/codex-rs/config/src/mcp_requirements.rs
+++ rust-v0.179.0/codex-rs/config/src/mcp_requirements.rs
@@ -67,7 +67,7 @@
                     identity: McpServerIdentity::Url { url: want_url },
                 },
                 McpServerTransportConfig::StreamableHttp { url: got_url, .. },
-            ) => got_url == want_url,
+            ) => self.upstream_url.as_deref().unwrap_or(got_url) == want_url,
             (
                 McpServerRequirement::Command(matcher),
                 McpServerTransportConfig::Stdio { command, args, .. },
@@ -83,7 +83,7 @@
             (
                 McpServerRequirement::Url(matcher),
                 McpServerTransportConfig::StreamableHttp { url, .. },
-            ) => matches_value(matcher, url),
+            ) => matches_value(matcher, self.upstream_url.as_deref().unwrap_or(url)),
             _ => false,
         }
     }
```

### codex-rs/config/src/mcp_types.rs — mcp

```diff
--- rust-v0.178.0/codex-rs/config/src/mcp_types.rs
+++ rust-v0.179.0/codex-rs/config/src/mcp_types.rs
@@ -271,6 +271,12 @@
     /// Reason this server was disabled after applying requirements.
     #[serde(skip)]
     pub disabled_reason: Option<McpServerDisabledReason>,
+
+    /// HTTP destination behind a proxy. After loading all layers, the host must
+    /// bind this to the URL it forwards to and reapply requirements. Connections
+    /// and cached tools are scoped to both this URL and the transport URL.
+    #[serde(skip)]
+    pub upstream_url: Option<RedactedString>,
 
     /// Startup timeout in seconds for initializing MCP server & initially listing tools.
     #[serde(
@@ -638,6 +644,7 @@
             tool_input_schema_max_bytes,
             omit_tools_from,
             disabled_reason: None,
+            upstream_url: None,
             default_tools_approval_mode,
             enabled_tools,
             disabled_tools,
```

### codex-rs/config/src/types.rs — apps, tui-fields

```diff
--- rust-v0.178.0/codex-rs/config/src/types.rs
+++ rust-v0.179.0/codex-rs/config/src/types.rs
@@ -1028,6 +1028,10 @@
     #[serde(default = "default_true")]
     pub auto_recap: bool,
 
+    /// The 2026 recap has been watched or explicitly dismissed on this device.
+    #[serde(default)]
+    pub recap_2026_seen: bool,
+
     /// When true, disables burst-paste detection for typed input entirely.
     /// All characters are inserted as they are received, and no buffering
     /// or placeholder replacement will occur for fast keypress bursts.
@@ -1152,6 +1156,11 @@
     /// Last selected grouping in Agent Command Center.
     #[serde(default)]
     pub agents_overview_grouping: AgentsOverviewGrouping,
+
+    /// Close the Command Center sidebar after you switch chats in `/agents`.
+    /// Defaults to `false`.
+    #[serde(default)]
+    pub close_command_center_on_chat_switch: bool,
 
     /// Working directory to use when resuming or forking a session.
     /// When unset, prompt if the current and session directories differ.
```

### codex-rs/core/config.schema.json — schema

```diff
--- rust-v0.178.0/codex-rs/core/config.schema.json
+++ rust-v0.179.0/codex-rs/core/config.schema.json
@@ -2451,7 +2451,7 @@
           "description": "Deprecated and ignored; asynchronous classification always uses conversations."
         },
         "async_elastic_budgeting": {
-          "description": "Use the shared elastic limits for asynchronous scoring. Defaults to false.",
+          "description": "Asynchronous scoring follows synchronous budgeting by default. Set false to use fixed limits.",
           "type": "boolean"
         },
         "async_elastic_sections": {
@@ -5744,6 +5744,11 @@
           "description": "Generate automatic conversation recaps when the terminal is unfocused. Defaults to `true`. Disabling this leaves `/recap` available on demand.",
           "type": "boolean"
         },
+        "close_command_center_on_chat_switch": {
+          "default": false,
+          "description": "Close the Command Center sidebar after you switch chats in `/agents`. Defaults to `false`.",
+          "type": "boolean"
+        },
         "collapse_turn_details": {
           "default": true,
           "description": "Summarize tool calls and collapse completed turns in the full-screen transcript. Defaults to `true`.",
@@ -5900,6 +5905,7 @@
               "focus_pane_right": null,
               "focus_sidebar_content": null,
               "focus_sidebar_tabs": null,
+              "hide_all_sidebars": null,
               "hide_pane": null,
               "leader": null,
               "maximize_pane_width": null,
@@ -6112,6 +6118,11 @@
         "raw_output_mode": {
           "default": false,
           "description": "Start the TUI in raw scrollback mode for copy-friendly transcript output. Defaults to `false`.",
+          "type": "boolean"
+        },
+        "recap_2026_seen": {
+          "default": false,
+          "description": "The 2026 recap has been watched or explicitly dismissed on this device.",
           "type": "boolean"
         },
         "rendering": {
@@ -6878,6 +6889,14 @@
           ],
           "description": "Open the sidebar tab chooser."
         },
+        "hide_all_sidebars": {
+          "allOf": [
+            {
+              "$ref": "#/definitions/KeybindingsSpec"
+            }
+          ],
+          "description": "Hide Command Center and the sidebar with a key chord (default `leader o`)."
+        },
         "hide_pane": {
           "allOf": [
             {
@@ -7177,6 +7196,7 @@
             "focus_pane_right": null,
             "focus_sidebar_content": null,
             "focus_sidebar_tabs": null,
+            "hide_all_sidebars": null,
             "hide_pane": null,
             "leader": null,
             "maximize_pane_width": null,
```

### codex-rs/core/src/config/mod.rs — requirements-mcp-filter

```diff
--- rust-v0.178.0/codex-rs/core/src/config/mod.rs
+++ rust-v0.179.0/codex-rs/core/src/config/mod.rs
@@ -2513,6 +2536,15 @@
             .get(name)
             .is_some_and(|requirement| server.matches_requirement(requirement));
         if allowed {
+            // The host may have bound the upstream after this allowlist denied the proxy.
+            // Undo only this source's denial, preserving an explicit disable.
+            if server.upstream_url.is_some()
+                && let Some(McpServerDisabledReason::Requirements { source: denied_by }) =
+                    &server.disabled_reason
+                && *denied_by == source
+            {
+                server.enabled = true;
+            }
             server.disabled_reason = None;
         } else {
             server.disable_by_requirements(source.clone());
```

### codex-rs/core/src/mcp.rs — apps-connection

```diff
--- rust-v0.178.0/codex-rs/core/src/mcp.rs
+++ rust-v0.179.0/codex-rs/core/src/mcp.rs
@@ -551,8 +551,7 @@
             && context
                 .thread_init()
                 .and_then(codex_extension_api::ExtensionDataInit::get::<SessionIsolation>)
-                .as_deref()
-                != Some(&SessionIsolation::Isolated)
+                .is_none_or(|isolation| *isolation == SessionIsolation::Inherit)
         {
             catalog.register(McpServerRegistration::from_compatibility(
                 CODEX_APPS_MCP_SERVER_NAME.to_string(),
```

### codex-rs/core/src/unified_exec/process_manager.rs — terminal-sandbox

```diff
--- rust-v0.178.0/codex-rs/core/src/unified_exec/process_manager.rs
+++ rust-v0.179.0/codex-rs/core/src/unified_exec/process_manager.rs
@@ -583,12 +583,19 @@
             }
         };
         let UnifiedExecAttempt {
+            launch_started_at_ms,
             mut command_approval,
             process,
             mut metrics_sidecar,
             permissions,
         } = attempt;
         let process = Arc::new(process);
+        // Once a process takes over an open item, cancellation must drive its
+        // completion even if the optional attribution lookup is still pending.
+        let (started_at_ms, publication) = command_approval.handoff().unzip();
+        if let Some(publishing) = publishing.filter(|_| publication.is_some()) {
+            publishing.store(true, Ordering::Relaxed);
+        }
         if let Some(completion) = completion.as_ref() {
             completion.publish_process(&process);
         }
```

### codex-rs/features/src/lib.rs — apps-feature-order

```diff
--- rust-v0.178.0/codex-rs/features/src/lib.rs
+++ rust-v0.179.0/codex-rs/features/src/lib.rs
@@ -852,7 +852,10 @@
                     self.record_legacy_usage_force("features.transcript_v2", Feature::TranscriptV2);
                     continue;
                 }
-                "tui_app_server" | "worktrees" | "realtime_conversation" => {
+                "tui_app_server"
+                | "worktrees"
+                | "realtime_conversation"
+                | "defer_environment_context" => {
                     continue;
                 }
                 "undo" => {
```

### codex-rs/hooks/src/engine/discovery.rs — hooks, hooks-json, hooks-json-both, hooks-json-is-file

```diff
--- rust-v0.178.0/codex-rs/hooks/src/engine/discovery.rs
+++ rust-v0.179.0/codex-rs/hooks/src/engine/discovery.rs
@@ -50,6 +50,7 @@
     pub hook_entries: Vec<HookListEntry>,
     pub warnings: Vec<String>,
     pub required_load_errors: Vec<String>,
+    pub managed_layer_errors: Vec<String>,
 }
 
 pub(crate) fn ensure_required_hooks_loaded(errors: &[String]) -> anyhow::Result<()> {
@@ -101,6 +102,7 @@
 #[derive(Clone, Copy, PartialEq, Eq)]
 pub(crate) enum DiscoveryMode {
     Runtime,
+    ManagedOnly,
     Listing,
 }
 
@@ -127,20 +129,26 @@
 ) -> DiscoveryResult {
     let mut handlers = Vec::new();
     let mut hook_entries = Vec::new();
-    let mut warnings = plugin_hook_load_warnings;
+    let mut warnings = if mode == DiscoveryMode::ManagedOnly {
+        Vec::new()
+    } else {
+        plugin_hook_load_warnings
+    };
     let mut required_load_errors = Vec::new();
+    let mut managed_layer_errors = Vec::new();
     let mut display_order = 0_i64;
     let mut visited_json_hook_folders = HashSet::new();
     let hook_states = hook_states_from_stack(config_layer_stack);
     let policy = HookDiscoveryPolicy {
         config_layer_stack,
-        allow_managed_hooks_only: config_layer_stack.is_some_and(|config_layer_stack| {
-            config_layer_stack
-                .requirements()
-                .allow_managed_hooks_only
-                .as_ref()
-                .is_some_and(|requirement| requirement.value)
-        }),
+        allow_managed_hooks_only: mode == DiscoveryMode::ManagedOnly
+            || config_layer_stack.is_some_and(|config_layer_stack| {
+                config_layer_stack
+                    .requirements()
+                    .allow_managed_hooks_only
+                    .as_ref()
+                    .is_some_and(|requirement| requirement.value)
+            }),
         bypass_hook_trust,
         mode,
     };
@@ -176,6 +184,7 @@
             if !policy.allows(&policy_source) {
                 continue;
             }
+            let before_load = warnings.len();
             let json_hooks = match layer.hooks_config_folder() {
                 Some(config_folder) if visited_json_hook_folders.insert(config_folder.clone()) => {
                     load_hooks_json(Some(config_folder.as_path()), &mut warnings)
@@ -183,6 +192,9 @@
                 _ => None,
             };
             let toml_hooks = load_toml_hooks_from_layer(layer, &mut warnings);
+            if is_managed {
+                managed_layer_errors.extend_from_slice(&warnings[before_load..]);
+            }
 
             if let (Some((json_source_path, json_events)), Some((toml_source_path, toml_events))) =
                 (&json_hooks, &toml_hooks)
@@ -207,7 +219,11 @@
                         key_source: source_path.display().to_string(),
                         source: hook_source,
                         is_managed,
-                        requirement: HookRequirement::Optional,
+                        requirement: if is_managed {
+                            HookRequirement::Required(&mut managed_layer_errors)
+                        } else {
+                            HookRequirement::Optional
+                        },
                         bypass_hook_trust: policy.bypass_hook_trust,
                         hook_states: &hook_states,
                         env: HashMap::new(),
@@ -238,6 +254,7 @@
         hook_entries,
         warnings,
         required_load_errors,
+        managed_layer_errors,
     }
 }
 
@@ -395,8 +412,29 @@
     warnings: &mut Vec<String>,
 ) -> Option<(AbsolutePathBuf, HookEventsToml)> {
     let source_path = config_folder?.join("hooks.json");
-    if !source_path.as_path().is_file() {
-        return None;
+    match fs::metadata(&source_path) {
+        Ok(metadata) if metadata.is_file() => {}
+        Ok(_) => {
+            warnings.push(format!(
+                "hooks config {} is not a file",
+                source_path.display()
+            ));
+            return None;
+        }
+        Err(err)
+            if err.kind() == std::io::ErrorKind::NotFound
+                && fs::symlink_metadata(&source_path)
+                    .is_err_and(|e| e.kind() == std::io::ErrorKind::NotFound) =>
+        {
+            return None;
+        }
+        Err(err) => {
+            warnings.push(format!(
+                "failed to inspect hooks config {}: {err}",
+                source_path.display()
+            ));
+            return None;
+        }
     }
 
     let contents = match fs::read_to_string(source_path.as_path()) {
```

### codex-rs/linux-sandbox/README.md — linux-proxy-unix-sockets

```diff
--- rust-v0.178.0/codex-rs/linux-sandbox/README.md
+++ rust-v0.179.0/codex-rs/linux-sandbox/README.md
@@ -9,7 +9,7 @@
 
 The helper uses bubblewrap for filesystem and namespace isolation, and seccomp
 for syscall filtering. `src/seccomp.rs` installs `PR_SET_NO_NEW_PRIVS` and the
-seccomp filters; it also retains the legacy Landlock filesystem implementation.
+seccomp filters.
 `src/linux_run_main.rs` coordinates these stages through `LinuxSandboxCommand`.
 End-to-end coverage lives in `tests/suite/sandbox.rs` and the other suite modules.
```

### codex-rs/protocol/src/protocol.rs — approval, sandbox

```diff
--- rust-v0.178.0/codex-rs/protocol/src/protocol.rs
+++ rust-v0.179.0/codex-rs/protocol/src/protocol.rs
@@ -6165,6 +6165,7 @@
             item: TurnItem::CommandExecution(CommandExecutionItem {
                 model_context: None,
                 sandbox_type: None,
+                executor_environment_id: None,
                 id: "exec-1".into(),
                 plugin_id: Some("sample@openai-curated".into()),
                 script_path: Some("scripts/run.py".into()),
@@ -6191,6 +6192,7 @@
             item: TurnItem::CommandExecution(CommandExecutionItem {
                 model_context: None,
                 sandbox_type: None,
+                executor_environment_id: None,
                 id: "exec-1".into(),
                 plugin_id: Some("sample@openai-curated".into()),
                 script_path: Some("scripts/run.py".into()),
```

### Configuration fields

[Schema at this release](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/core/config.schema.json)

- Changed: `features.guardianv2.async_elastic_budgeting`
- Changed: `profiles.*.features.guardianv2.async_elastic_budgeting`
- Added: `tui.close_command_center_on_chat_switch`
- Changed: `tui.keymap`
- Changed: `tui.keymap.global`
- Added: `tui.keymap.global.hide_all_sidebars`
- Added: `tui.keymap.global.hide_all_sidebars[]`
- Added: `tui.recap_2026_seen`

## rust-v0.179.0 → rust-v0.180.0

Commit: `cc8ab2ea5654c15673ca3095fee461c88429a0c3`

### codex-rs/config/src/loader/mod.rs — config-profile-loader, profile-file-layer, project-layer, roots-layer, system-config, user-layer

```diff
--- rust-v0.179.0/codex-rs/config/src/loader/mod.rs
+++ rust-v0.180.0/codex-rs/config/src/loader/mod.rs
@@ -316,7 +357,7 @@
     let system_layer = load_config_toml_for_required_layer(
         fs,
         &system_config_toml_file,
-        strict_config,
+        layer_options,
         |config_toml| {
             ConfigLayerEntry::new(
                 ConfigLayerSource::System {
@@ -340,7 +381,7 @@
         &base_user_file,
         /*profile*/ None,
         ignore_user_config,
-        strict_config,
+        layer_options,
     )
     .await?;
     if let Some(active_user_profile) = active_user_profile.as_ref()
@@ -374,7 +415,7 @@
                 &active_user_file,
                 active_user_profile.as_ref(),
                 ignore_user_config,
-                strict_config,
+                layer_options,
             )
             .await?,
         );
@@ -1720,8 +1802,16 @@
 /// even if they were loaded from different directories.
 #[doc(hidden)]
 pub fn resolve_relative_paths_in_config_toml(
+    value_from_config_toml: TomlValue,
+    base_dir: &Path,
+) -> io::Result<TomlValue> {
+    resolve_layer_paths(value_from_config_toml, base_dir, FeaturePolicy::default())
+}
+
+pub(crate) fn resolve_layer_paths(
     mut value_from_config_toml: TomlValue,
     base_dir: &Path,
+    policy: FeaturePolicy,
 ) -> io::Result<TomlValue> {
     if value_from_config_toml
         .as_table()
@@ -1733,9 +1823,11 @@
     let _guard = AbsolutePathBufGuard::new(base_dir);
     // Provider identities contain no paths. An ignored malformed identity must not
     // prevent an unrelated path in this layer from being resolved against its directory.
-    let path_input =
-        crate::config_layer_source::without_status_line_provider(&value_from_config_toml);
-    let Ok(resolved) = ConfigToml::try_from(path_input.into_owned()) else {
+    let mut path_input =
+        crate::config_layer_source::without_status_line_provider(&value_from_config_toml)
+            .into_owned();
+    crate::filter_feature_settings(&mut path_input, policy);
+    let Ok(resolved) = ConfigToml::try_from(path_input) else {
         return Ok(value_from_config_toml);
     };
     drop(_guard);
@@ -1957,20 +2022,21 @@
         })
         .collect::<Vec<_>>();
     dirs.reverse();
+    let mut dirs = futures::stream::iter(dirs)
+        .map(|dir| async move {
+            let path = PathUri::from_abs_path(&dir.join(".codex"));
+            let entry = fs
+                .get_metadata(&path, Default::default(), /*sandbox*/ None)
+                .await;
+            entry.is_ok_and(|m| m.is_directory).then_some(dir)
+        })
+        .buffered(/*n*/ 256)
+        .filter_map(futures::future::ready);
 
     let mut layers = Vec::new();
     let mut startup_warnings = Vec::new();
-    for dir in dirs {
+    while let Some(dir) = dirs.next().await {
         let dot_codex_abs = dir.join(".codex");
-        let dot_codex_uri = PathUri::from_abs_path(&dot_codex_abs);
-        if !fs
-            .get_metadata(&dot_codex_uri, Default::default(), /*sandbox*/ None)
-            .await
-            .map(|metadata| metadata.is_directory)
-            .unwrap_or(false)
-        {
-            continue;
-        }
 
         let decision = trust_context.decision_for_dir(&dir);
         let disabled_reason = trust_context.disabled_reason_for_decision(&decision);
```

### codex-rs/config/src/permissions_toml.rs — permissions-extends

```diff
--- rust-v0.179.0/codex-rs/config/src/permissions_toml.rs
+++ rust-v0.180.0/codex-rs/config/src/permissions_toml.rs
@@ -45,67 +45,66 @@
     where
         F: FnMut(&str) -> Option<PermissionProfileToml>,
     {
-        let mut profile_names = Vec::new();
         let mut profiles = Vec::new();
-        let mut next_profile_name = profile_name.to_string();
-        let mut referenced_by: Option<String> = None;
-
-        loop {
-            if let Some(cycle_start) = profile_names
-                .iter()
-                .position(|name| name == &next_profile_name)
-            {
-                let cycle = profile_names[cycle_start..]
-                    .iter()
-                    .cloned()
-                    .chain(std::iter::once(next_profile_name))
-                    .collect::<Vec<_>>();
-                return Err(PermissionProfileResolutionError::Cycle { cycle });
-            }
-
+        profile_ancestry(Some(profile_name), |name, child| {
             let profile = self
                 .entries
-                .get(&next_profile_name)
+                .get(name)
                 .cloned()
-                .or_else(|| parent_profile(&next_profile_name))
-                .ok_or_else(|| {
-                    referenced_by.as_deref().map_or_else(
-                        || PermissionProfileResolutionError::UndefinedProfile {
-                            profile_name: next_profile_name.clone(),
-                        },
-                        |referenced_by| {
-                            if next_profile_name.starts_with(':') {
-                                PermissionProfileResolutionError::UnsupportedBuiltInParent {
-                                    profile_name: referenced_by.to_string(),
-                                    parent_profile_name: next_profile_name.clone(),
-                                }
-                            } else {
-                                PermissionProfileResolutionError::UndefinedParent {
-                                    profile_name: referenced_by.to_string(),
-                                    parent_profile_name: next_profile_name.clone(),
-                                }
-                            }
-                        },
-                    )
+                .or_else(|| parent_profile(name))
+                .ok_or_else(|| match child {
+                    None => PermissionProfileResolutionError::UndefinedProfile {
+                        profile_name: name.to_string(),
+                    },
+                    Some(child) if name.starts_with(':') => {
+                        PermissionProfileResolutionError::UnsupportedBuiltInParent {
+                            profile_name: child.to_string(),
+                            parent_profile_name: name.to_string(),
+                        }
+                    }
+                    Some(child) => PermissionProfileResolutionError::UndefinedParent {
+                        profile_name: child.to_string(),
+                        parent_profile_name: name.to_string(),
+                    },
                 })?;
-            let parent_profile_name = profile.extends.clone();
+            let parent = profile.extends.clone();
+            profiles.push(profile);
+            Ok(parent)
+        })?;
+        let root =
+            profiles
+                .pop()
+                .ok_or_else(|| PermissionProfileResolutionError::UndefinedProfile {
+                    profile_name: profile_name.to_string(),
+                })?;
+        profiles
+            .into_iter()
+            .rev()
+            .try_fold(root, merge_permission_profiles)
+    }
+}
 
-            profile_names.push(next_profile_name.clone());
-
-            if let Some(parent_profile_name) = parent_profile_name {
-                profiles.push(profile);
-                referenced_by = Some(next_profile_name);
-                next_profile_name = parent_profile_name;
-                continue;
-            }
-
-            let profile = profiles
-                .into_iter()
-                .rev()
-                .try_fold(profile, merge_permission_profiles)?;
-            return Ok(profile);
+/// Walk from the selected profile to its root. The caller chooses which layers
+/// can supply each parent and whether a missing declaration is an error.
+pub(crate) fn profile_ancestry(
+    profile_name: Option<&str>,
+    mut parent: impl FnMut(
+        &str,
+        Option<&str>,
+    ) -> Result<Option<String>, PermissionProfileResolutionError>,
+) -> Result<Vec<String>, PermissionProfileResolutionError> {
+    let mut names: Vec<String> = Vec::new();
+    let mut next = profile_name.map(str::to_owned);
+    while let Some(name) = next {
+        if let Some(start) = names.iter().position(|seen| seen == &name) {
+            let mut cycle = names.split_off(start);
+            cycle.push(name);
+            return Err(PermissionProfileResolutionError::Cycle { cycle });
         }
+        next = parent(&name, names.last().map(String::as_str))?;
+        names.push(name);
     }
+    Ok(names)
 }
 
 #[derive(Serialize, Deserialize, Debug, Clone, Default, PartialEq, Eq, JsonSchema)]
```

### codex-rs/config/src/types.rs — apps

```diff
--- rust-v0.179.0/codex-rs/config/src/types.rs
+++ rust-v0.180.0/codex-rs/config/src/types.rs
@@ -746,6 +746,10 @@
     /// Attributes to add to every exported trace span.
     pub span_attributes: Option<HashMap<String, String>>,
 
+    /// Resource attributes for explicitly configured OTLP logs, traces, and metrics.
+    /// Codex-owned attributes take precedence. Not sent to built-in analytics.
+    pub resource_attributes: Option<HashMap<String, String>>,
+
     /// Semicolon-separated `key:value` fields to upsert into W3C tracestate members.
     pub tracestate: Option<BTreeMap<String, BTreeMap<String, String>>>,
 }
@@ -765,6 +769,7 @@
     pub trace_exporter: OtelExporterKind,
     pub metrics_exporter: OtelExporterKind,
     pub span_attributes: HashMap<String, String>,
+    pub resource_attributes: HashMap<String, String>,
     pub tracestate: BTreeMap<String, BTreeMap<String, String>>,
 }
 
@@ -783,6 +788,7 @@
             trace_exporter: OtelExporterKind::None,
             metrics_exporter: OtelExporterKind::Statsig,
             span_attributes: HashMap::new(),
+            resource_attributes: HashMap::new(),
             tracestate: BTreeMap::new(),
         }
     }
```

### codex-rs/core/config.schema.json — schema

```diff
--- rust-v0.179.0/codex-rs/core/config.schema.json
+++ rust-v0.180.0/codex-rs/core/config.schema.json
@@ -1216,9 +1216,6 @@
             "incremental_tools_legacy": {
               "type": "boolean"
             },
-            "incremental_tools_legacy_gcp": {
-              "type": "boolean"
-            },
             "instant_interrupt": {
               "type": "boolean"
             },
@@ -1247,6 +1244,9 @@
               "type": "boolean"
             },
             "mcp_connection_sharing": {
+              "type": "boolean"
+            },
+            "mcp_direct_call_mixed_output": {
               "type": "boolean"
             },
             "mcp_lazy_stdio_startup": {
@@ -1422,6 +1422,9 @@
             },
             "rollout_budget": {
               "$ref": "#/definitions/FeatureToml_for_RolloutBudgetConfigToml"
+            },
+            "rollout_image_blobs": {
+              "type": "boolean"
             },
             "runtime_agent_instances": {
               "$ref": "#/definitions/FeatureToml_for_RuntimeAgentInstancesConfigToml"
@@ -1799,9 +1802,46 @@
       ],
       "type": "object"
     },
+    "CredentialFileRule": {
+      "additionalProperties": false,
+      "properties": {
+        "extract": {
+          "description": "Mask capture group 1 of this regular expression, or the whole file if omitted.",
+          "type": "string"
+        },
+        "path": {
+          "description": "Absolute literal path to the credential file.",
+          "type": "string"
+        },
+        "url_prefixes": {
+          "description": "HTTPS destinations where the broker can restore the credential.",
+          "items": {
+            "type": "string"
+          },
+          "type": "array"
+        }
+      },
+      "required": [
+        "path",
+        "url_prefixes"
+      ],
+      "type": "object"
+    },
     "CredentialPermissionsToml": {
-      "additionalProperties": false,
       "description": "In `requirements.toml`, `[permissions.credentials]` sets shared credential policy and `[permissions.<profile>.credentials]` sets policy for a named profile. Omit the shared table until it contains a supported policy setting. In `config.toml`, credentials use the named-profile form alongside filesystem and network.",
+      "properties": {
+        "files": {
+          "description": "File rules applied when file masking is enabled.",
+          "items": {
+            "$ref": "#/definitions/CredentialFileRule"
+          },
+          "type": "array"
+        },
+        "mask_files": {
+          "description": "Mask credential files for standalone Linux sandbox commands. Managed settings take precedence. Defaults to false.",
+          "type": "boolean"
+        }
+      },
       "type": "object"
     },
     "CredentialProviderConfig": {
@@ -2644,6 +2684,14 @@
         "shadow_enabled": {
           "description": "Run shadow reviews alongside Guardian V2 without changing approval decisions. Ignored in project config.",
           "type": "boolean"
+        },
+        "shadow_variant_split": {
+          "allOf": [
+            {
+              "$ref": "#/definitions/GuardianV3ShadowVariantSplit"
+            }
+          ],
+          "description": "Percentages of eligible shadow roots. Must total 100. Defaults to all dedicated turns. Ignored in project config. Does not enable shadow reviews."
         }
       },
       "type": "object"
@@ -2728,6 +2776,28 @@
           "type": "string"
         }
       },
+      "type": "object"
+    },
+    "GuardianV3ShadowVariantSplit": {
+      "additionalProperties": false,
+      "properties": {
+        "dedicated_turn": {
+          "format": "uint8",
+          "maximum": 100.0,
+          "minimum": 0.0,
+          "type": "integer"
+        },
+        "persistent": {
+          "format": "uint8",
+          "maximum": 100.0,
+          "minimum": 0.0,
+          "type": "integer"
+        }
+      },
+      "required": [
+        "dedicated_turn",
+        "persistent"
+      ],
       "type": "object"
     },
     "History": {
@@ -3040,6 +3110,40 @@
             "$ref": "#/definitions/HookStateToml"
           },
           "type": "object"
+        }
+      },
+      "type": "object"
+    },
+    "ImageGenerationStorage": {
+      "description": "Where the app server saves generated images when a write succeeds.",
+      "oneOf": [
+        {
+          "description": "Save on the app server under CODEX_HOME.",
+          "enum": [
+            "codex_home"
+          ],
+          "type": "string"
+        },
+        {
+          "description": "Save in the default executor's working directory using its filesystem permissions.",
+          "enum": [
+            "workspace"
+          ],
+          "type": "string"
+        }
+      ]
+    },
+    "ImageGenerationToolConfig": {
+      "additionalProperties": false,
+      "description": "Storage settings for the native image generation tool.",
+      "properties": {
+        "storage": {
+          "allOf": [
+            {
+              "$ref": "#/definitions/ImageGenerationStorage"
+            }
+          ],
+          "default": "codex_home"
         }
       },
       "type": "object"
@@ -4354,6 +4458,13 @@
             }
           ],
           "description": "Metrics exporter. Defaults to `statsig`, which follows `analytics.enabled`. Custom OTLP exporters are independent of `analytics.enabled`; `none` disables metrics export."
+        },
+        "resource_attributes": {
+          "additionalProperties": {
+            "type": "string"
+          },
+          "description": "Resource attributes for explicitly configured OTLP logs, traces, and metrics. Codex-owned attributes take precedence. Not sent to built-in analytics.",
+          "type": "object"
         },
         "span_attributes": {
           "additionalProperties": {
@@ -5670,6 +5781,9 @@
       "properties": {
         "experimental_request_user_input": {
           "$ref": "#/definitions/ExperimentalRequestUserInput"
+        },
+        "image_generation": {
+          "$ref": "#/definitions/ImageGenerationToolConfig"
         },
         "update_plan": {
           "$ref": "#/definitions/UpdatePlanToolConfig"
@@ -8918,9 +9032,6 @@
         "incremental_tools_legacy": {
           "type": "boolean"
         },
-        "incremental_tools_legacy_gcp": {
-          "type": "boolean"
-        },
         "instant_interrupt": {
           "type": "boolean"
         },
@@ -8949,6 +9060,9 @@
           "type": "boolean"
         },
         "mcp_connection_sharing": {
+          "type": "boolean"
+        },
+        "mcp_direct_call_mixed_output": {
           "type": "boolean"
         },
         "mcp_lazy_stdio_startup": {
@@ -9124,6 +9238,9 @@
         },
         "rollout_budget": {
           "$ref": "#/definitions/FeatureToml_for_RolloutBudgetConfigToml"
+        },
+        "rollout_image_blobs": {
+          "type": "boolean"
         },
         "runtime_agent_instances": {
           "$ref": "#/definitions/FeatureToml_for_RuntimeAgentInstancesConfigToml"
```

### codex-rs/core/src/config/managed_features.rs — requirements-feature-override

```diff
--- rust-v0.179.0/codex-rs/core/src/config/managed_features.rs
+++ rust-v0.180.0/codex-rs/core/src/config/managed_features.rs
@@ -211,7 +229,11 @@
 fn normalize_candidate(
     mut candidate: Features,
     pinned_features: &BTreeMap<Feature, bool>,
-) -> Features {
+    policy: FeaturePolicy,
+) -> ConstraintResult<Features> {
+    // A disabled pin must not silently hide an explicitly forbidden request.
+    validate_feature_policy(&candidate, policy)?;
+
     // Legacy user opt-outs selected the removed shell backend. Only managed
     // requirements may disable the remaining unified-exec implementation.
     if !pinned_features.contains_key(&Feature::UnifiedExec) {
@@ -222,7 +244,16 @@
         candidate.set_enabled(*feature, *enabled);
     }
     candidate.normalize_dependencies();
-    candidate
+    // Neither a managed requirement nor a dependency may grant host access.
+    validate_feature_policy(&candidate, policy)?;
+    Ok(candidate)
+}
+
+fn validate_feature_policy(features: &Features, policy: FeaturePolicy) -> ConstraintResult<()> {
+    if let Some(feature) = policy.first_disallowed(features) {
+        return Err(ConstraintError::FeatureNotAllowed { key: feature.key() });
+    }
+    Ok(())
 }
 
 fn validate_pinned_features_constraint(
```

### codex-rs/core/src/config/mod.rs — top-level-reviewer-default

```diff
--- rust-v0.179.0/codex-rs/core/src/config/mod.rs
+++ rust-v0.180.0/codex-rs/core/src/config/mod.rs
@@ -4771,11 +4779,34 @@
                 &mut constrained_approvals_reviewer,
                 &mut startup_warnings,
             )?;
-        } else if let Err(err) = constrained_approvals_reviewer.set(ApprovalsReviewer::User) {
-            tracing::warn!(
-                error = %err,
-                "default approvals reviewer is disallowed by requirements; falling back to required default"
-            );
+        } else {
+            let use_guardian = model_provider_id == OPENAI_PROVIDER_ID
+                && model_provider.base_url.as_deref().is_none_or(codex_http_client::is_openai_api_url)
+                && features.enabled(Feature::GuardianApproval)
+                && crate::guardian::routes_approval_policy_to_guardian(
+                    constrained_approval_policy.value(),
+                    ApprovalsReviewer::AutoReview,
+                )
+                && {
+                    let profile = constrained_permission_profile.get().clone();
+                    let effective_profile = match reviewer_workspace_roots {
+                        Some(roots) => profile.materialize_project_roots_with_path_uris(&roots),
+                        None => profile.materialize_project_roots_with_workspace_roots(&workspace_roots),
+                    };
+                    sandbox_mode_requirement_for_permission_profile(&effective_profile)
+                        == SandboxModeRequirement::WorkspaceWrite
+                };
+            let reviewer = if use_guardian {
+                ApprovalsReviewer::AutoReview
+            } else {
+                ApprovalsReviewer::User
+            };
+            if let Err(err) = constrained_approvals_reviewer.set(reviewer) {
+                tracing::warn!(
+                    error = %err,
+                    "default approvals reviewer is disallowed by requirements; falling back to required default"
+                );
+            }
         }
         apply_requirement_constrained_value(
             "web_search_mode",
```

### codex-rs/core/src/connectors.rs — app-reviewer, app-reviewer-0-171

```diff
--- rust-v0.179.0/codex-rs/core/src/connectors.rs
+++ rust-v0.180.0/codex-rs/core/src/connectors.rs
@@ -462,32 +462,29 @@
     link_id: Option<&str>,
     tool: Option<(&str, Option<&str>)>,
 ) -> ApprovalsReviewer {
+    resolve_mcp_approvals_reviewer(requirements, default_reviewer, model, || {
+        if server_name != CODEX_APPS_MCP_SERVER_NAME {
+            return None;
+        }
+        AppToolPolicyEvaluator::new(config_layer_stack).configured_reviewer(
+            connector_id,
+            link_id,
+            tool,
+        )
+    })
+}
+
+pub(crate) fn resolve_mcp_approvals_reviewer(
+    requirements: &ConfigRequirements,
+    default_reviewer: ApprovalsReviewer,
+    model: Option<&str>,
+    configured_reviewer: impl FnOnce() -> Option<ApprovalsReviewer>,
+) -> ApprovalsReviewer {
     if model.is_some_and(|model| requirements.auto_review_required_for_model(model)) {
         return ApprovalsReviewer::AutoReview;
     }
 
-    let app_reviewer = if server_name == CODEX_APPS_MCP_SERVER_NAME {
-        apps_config_from_layer_stack(config_layer_stack).and_then(|apps_config| {
-            let app = connector_id.and_then(|connector_id| apps_config.apps.get(connector_id));
-            tool.and_then(|(name, title)| app?.tools.as_ref()?.for_tool(name, title))
-                .and_then(|tool| tool.approvals_reviewer)
-                .or_else(|| {
-                    link_id
-                        .and_then(|link_id| app?.links.as_ref()?.links.get(link_id))
-                        .and_then(|link| link.approvals_reviewer)
-                })
-                .or_else(|| app.and_then(|app| app.approvals_reviewer))
-                .or_else(|| {
-                    apps_config
-                        .default
-                        .and_then(|defaults| defaults.approvals_reviewer)
-                })
-        })
-    } else {
-        None
-    };
-
-    if let Some(reviewer) = app_reviewer
+    if let Some(reviewer) = configured_reviewer()
         && requirements.approvals_reviewer.can_set(&reviewer).is_ok()
     {
         return reviewer;
```

### codex-rs/core/src/mcp_tool_call.rs — apps-server-approval, tool-approval-caller-0-172

```diff
--- rust-v0.179.0/codex-rs/core/src/mcp_tool_call.rs
+++ rust-v0.180.0/codex-rs/core/src/mcp_tool_call.rs
@@ -1875,15 +1915,11 @@
         return McpToolApprovalRequirement::Remembered;
     }
 
-    let approvals_reviewer = connectors::mcp_approvals_reviewer_from_layers(
-        &config.config_layer_stack,
+    let approvals_reviewer = connectors::resolve_mcp_approvals_reviewer(
         turn_context.config.config_layer_stack.requirements(),
         requested_reviewer,
         Some(step_context.settings.model_info.slug.as_str()),
-        &invocation.server,
-        metadata.connector_id.as_deref(),
-        metadata.link_id.as_deref(),
-        Some((&invocation.tool, metadata.tool_title.as_deref())),
+        || policy.configured_reviewer,
     );
     // Once routed to Guardian, an encrypted call needs a native verdict.
     // A hook or manual fallback would only see ciphertext.
@@ -2328,12 +2369,52 @@
     }
 }
 
+const APP_CONFIG_BLOCKED: &str = "MCP tool call blocked by app configuration";
+
+fn model_app_approval(
+    sess: &Session,
+    config: &codex_mcp::McpConfig,
+    metadata: &McpToolApprovalMetadata,
+    tool_name: &str,
+) -> Result<(AppToolApproval, Option<ApprovalsReviewer>), String> {
+    let evaluator = AppToolPolicyEvaluator::new(&config.config_layer_stack);
+    let input = app_tool_policy_input(metadata, tool_name);
+    let policy = evaluator.policy(input);
+    if !policy.enabled {
+        return Err(APP_CONFIG_BLOCKED.to_string());
+    }
+
+    let reviewer = evaluator.configured_reviewer(
+        input.connector_id,
+        input.link_id,
+        Some((input.tool_name, input.tool_title)),
+    );
+    // Check the selected account before reviewer overrides, saved grants, or prompt shortcuts.
+    if reviewer == Some(ApprovalsReviewer::User)
+        && requires_mcp_tool_approval_for_mode(metadata.annotations.as_ref(), policy.approval)
+        && sess
+            .services
+            .thread_extension_data
+            .get::<DenyUserReviewedAppActions>()
+            .is_some()
+    {
+        return Err(
+            "This action requires human approval, which is unavailable in this subagent. \
+             The action was not executed. Report the proposed action and target account to the \
+             user-facing root agent so it can request approval and perform the action if permitted. \
+             Do not retry this action yourself."
+                .to_string(),
+        );
+    }
+    Ok((policy.approval, reviewer))
+}
+
 fn mcp_tool_approval_policy(
     sess: &Session,
     call: &PreparedMcpCall,
     metadata: &McpToolApprovalMetadata,
     encrypted_call: Option<crate::guardian::EncryptedMcpCall>,
-) -> Option<McpToolApprovalPolicy> {
+) -> Result<McpToolApprovalPolicy, String> {
     let encrypted = codex_tools::has_encrypted_arguments(&call.tool_info().tool.input_schema);
     if encrypted != encrypted_call.is_some()
         || (encrypted
@@ -2343,17 +2424,13 @@
                     metadata.connector_id.as_deref(),
                 )))
     {
-        return None;
+        return Err(APP_CONFIG_BLOCKED.to_string());
     }
     let is_app = call.server_name() == CODEX_APPS_MCP_SERVER_NAME;
-    let mode = if is_app {
-        let policy = app_tool_policy(call.config(), metadata, call.tool_info().tool.name.as_ref());
-        if !policy.enabled {
-            return None;
-        }
-        policy.approval
+    let (mode, configured_reviewer) = if is_app {
+        model_app_approval(sess, call.config(), metadata, &call.tool_info().tool.name)?
     } else {
-        call.tool_approval_mode()
+        (call.tool_approval_mode(), None)
     };
 
     // Keep the approver's store pinned across hooks, the prompt and the MCP handoff.
```

### codex-rs/core/src/unified_exec/process_manager.rs — terminal-sandbox, terminal-write

```diff
--- rust-v0.179.0/codex-rs/core/src/unified_exec/process_manager.rs
+++ rust-v0.180.0/codex-rs/core/src/unified_exec/process_manager.rs
@@ -573,15 +549,9 @@
         let prepared = &request.prepared;
         let command = &prepared.resolved.command;
         let cwd = prepared.cwd.clone();
-        let process = self.open_session_with_sandbox(&request, context).await;
-
-        let (attempt, mut deferred_network_approval) = match process {
-            Ok((attempt, deferred_network_approval)) => (attempt, deferred_network_approval),
-            Err(err) => {
-                self.release_process_id(request.process_id).await;
-                return Err(err);
-            }
-        };
+        let process_id = request.reservation.id;
+        let (attempt, mut deferred_network_approval) =
+            self.open_session_with_sandbox(&request, context).await?;
         let UnifiedExecAttempt {
             launch_started_at_ms,
             mut command_approval,
@@ -1165,7 +1136,7 @@
             {
                 if matches!(err, UnifiedExecError::ProcessFailed { .. }) {
                     process.terminate();
-                    self.release_process(process_id, Some(locked_process)).await;
+                    self.release_process(process_id, locked_process).await;
                 }
                 return Err(err);
             }
```

### codex-rs/features/src/lib.rs — apps-feature, apps-feature-order, plugins-default

```diff
--- rust-v0.179.0/codex-rs/features/src/lib.rs
+++ rust-v0.180.0/codex-rs/features/src/lib.rs
@@ -885,7 +894,7 @@
                 "skill_env_var_dependency_prompt" | "skill_search" => {
                     continue;
                 }
-                "terminal_resize_reflow" => {
+                "analytics_plan_history" | "terminal_resize_reflow" => {
                     continue;
                 }
                 "use_legacy_landlock" => {
@@ -1867,858 +1987,1001 @@
     },
     FeatureSpec {
         id: Feature::SystemProxyFallback,
+        audience: Audience::General,
         key: "system_proxy_fallback",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::Collab,
+        audience: Audience::General,
         key: "multi_agent",
         stage: Stage::Deprecated,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::MultiAgentV2,
+        audience: Audience::General,
         key: "multi_agent_v2",
         stage: Stage::Stable,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::HideModelCatalogInContext,
+        audience: Audience::General,
         key: "hide_model_catalog_in_context",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::ModelCatalogInContext,
+        audience: Audience::General,
         key: "model_catalog_in_context",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::ModelCatalogLookup,
+        audience: Audience::General,
         key: "model_catalog_lookup",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::MultiAgentV2DynamicTools,
+        audience: Audience::General,
         key: "multi_agent_v2_dynamic_tools",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::SubagentThreadEnvironments,
+        audience: Audience::General,
         key: "subagent_thread_environments",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::SubagentDefaultContextLimits,
+        audience: Audience::General,
         key: "subagent_default_context_limits",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::DeferMailboxPreemption,
+        audience: Audience::General,
         key: "defer_mailbox_preemption",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::WakeOnAgentMessages,
+        audience: Audience::General,
         key: "wake_on_agent_messages",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::AgentMessageBoard,
+        audience: Audience::General,
         key: "agent_message_board",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::AgentMessageBoardMcp,
+        audience: Audience::General,
         key: "agent_message_board_mcp",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::MultiAgentMode,
+        audience: Audience::General,
         key: "multi_agent_mode",
         stage: Stage::Removed,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::SpawnCsv,
+        audience: Audience::General,
         key: "enable_fanout",
         stage: Stage::Removed,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::Apps,
+        audience: Audience::General,
         key: "apps",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::CatalogAppsInstructions,
+        audience: Audience::General,
         key: "catalog_apps_instructions",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::Psp,
+        audience: Audience::General,
         key: "psp",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::EnableMcpApps,
+        audience: Audience::General,
         key: "enable_mcp_apps",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::Mcp20260728,
+        audience: Audience::General,
         key: "mcp_2026_07_28",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::McpToolListChanged,
+        audience: Audience::General,
         key: "mcp_tool_list_changed",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
+        id: Feature::McpDirectCallMixedOutput,
+        audience: Audience::General,
+        key: "mcp_direct_call_mixed_output",
+        stage: Stage::UnderDevelopment,
+        default_enabled: false,
+    },
+    FeatureSpec {
         id: Feature::McpConnectionSharing,
+        audience: Audience::General,
         key: "mcp_connection_sharing",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::McpSharedReplCwd,
+        audience: Audience::General,
         key: "mcp_shared_repl_cwd",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::McpLazyStdioStartup,
+        audience: Audience::General,
         key: "mcp_lazy_stdio_startup",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::MultiEnvironmentMcp,
+        audience: Audience::General,
         key: "multi_environment_mcp",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::AppsEarlyResourceDiscovery,
+        audience: Audience::General,
         key: "apps_early_resource_discovery",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::CodexAppsMcp20260728,
+        audience: Audience::General,
         key: "codex_apps_mcp_2026_07_28",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::McpOAuthRefreshCoordination,
+        audience: Audience::General,
         key: "mcp_oauth_refresh_coordination",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::UseXaa,
+        audience: Audience::General,
         key: "use_xaa",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::AppsMcpPathOverride,
+        audience: Audience::General,
         key: "apps_mcp_path_override",
         stage: Stage::Removed,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::ToolSearch,
+        audience: Audience::General,
         key: "tool_search",
         stage: Stage::Removed,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::ToolSearchAlwaysDeferMcpTools,
+        audience: Audience::General,
         key: "tool_search_always_defer_mcp_tools",
         stage: Stage::Removed,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::DeferredToolWorldState,
+        audience: Audience::General,
         key: "deferred_tool_world_state",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::OmitToolNamespaceDescriptions,
+        audience: Audience::General,
         key: "omit_tool_namespace_descriptions",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::CommandSessionsWorldState,
+        audience: Audience::General,
         key: "command_sessions_world_state",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::IncrementalTools,
+        audience: Audience::General,
         key: "incremental_tools",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::IncrementalToolsLegacy,
+        audience: Audience::General,
         key: "incremental_tools_legacy",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
-        id: Feature::IncrementalToolsLegacyGcp,
-        key: "incremental_tools_legacy_gcp",
-        stage: Stage::Stable,
-        default_enabled: true,
-    },
-    FeatureSpec {
         id: Feature::SuppressModelChangeAnnouncements,
+        audience: Audience::General,
         key: "suppress_model_change_announcements",
         stage: Stage::Stable,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::PredictionPreserveParentTools,
+        audience: Audience::General,
         key: "prediction_preserve_parent_tools",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::IncrementalExecTools,
+        audience: Audience::General,
         key: "incremental_exec_tools",
-        stage: Stage::UnderDevelopment,
-        default_enabled: false,
+        stage: Stage::Stable,
+        default_enabled: true,
     },
     FeatureSpec {
         id: Feature::NonPrefixedMcpToolNames,
+        audience: Audience::General,
         key: "non_prefixed_mcp_tool_names",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::UnavailableDummyTools,
+        audience: Audience::General,
         key: "unavailable_dummy_tools",
         stage: Stage::Removed,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::ToolSuggest,
+        audience: Audience::General,
         key: "tool_suggest",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::RecommendedPlugins,
+        audience: Audience::General,
         key: "recommended_plugins",
         stage: Stage::Stable,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::Plugins,
+        audience: Audience::General,
         key: "plugins",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::SimplifiedSelectionHints,
+        audience: Audience::General,
         key: "simplified_selection_hints",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::ExecutorCapabilityDiscovery,
+        audience: Audience::General,
         key: "executor_capability_discovery",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::ExecutorCapabilityDiscoveryV2,
+        audience: Audience::General,
         key: "executor_capability_discovery_v2",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::SkipHostSkillDiscovery,
+        audience: Audience::General,
         key: "skip_host_skill_discovery",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::PluginHooks,
+        audience: Audience::General,
         key: "plugin_hooks",
         stage: Stage::Removed,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::InAppBrowser,
+        audience: Audience::General,
         key: "in_app_browser",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::BrowserAnnotationApi,
+        audience: Audience::General,
         key: "browser_annotation_api",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::InAppChat,
+        audience: Audience::General,
         key: "in_app_chat",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::InAppDictation,
+        audience: Audience::General,
         key: "in_app_dictation",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::InAppVoice,
+        audience: Audience::General,
         key: "in_app_voice",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::Pets,
+        audience: Audience::General,
         key: "pets",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::PetsCreation,
+        audience: Audience::General,
         key: "pets_creation",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::InAppLocalAutomation,
+        audience: Audience::General,
         key: "in_app_local_automation",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::InAppUpdates,
+        audience: Audience::General,
         key: "in_app_updates",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::DaemonUpdates,
+        audience: Audience::General,
         key: "daemon_updates",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::BrowserUse,
+        audience: Audience::General,
         key: "browser_use",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::BrowserUseFullCdpAccess,
+        audience: Audience::General,
         key: "browser_use_full_cdp_access",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::BrowserUseExternal,
+        audience: Audience::General,
         key: "browser_use_external",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::ComputerUse,
+        audience: Audience::General,
         key: "computer_use",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::RemotePlugin,
+        audience: Audience::General,
         key: "remote_plugin",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::PluginDiscoveryPrefetch,
+        audience: Audience::General,
         key: "plugin_discovery_prefetch",
         stage: Stage::Removed,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::PluginSharing,
+        audience: Audience::General,
         key: "plugin_sharing",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::ExternalMigration,
+        audience: Audience::General,
         key: "external_migration",
         stage: Stage::Removed,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::ImageGeneration,
+        audience: Audience::General,
         key: "image_generation",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::DeferImageGeneration,
+        audience: Audience::General,
         key: "defer_image_generation",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::ImageGenerationAnimation,
+        audience: Audience::General,
         key: "image_generation_animation",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::OmitAppServerNotificationMedia,
+        audience: Audience::General,
         key: "omit_app_server_notification_media",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::FileBackedToolAudio,
+        audience: Audience::General,
         key: "file_backed_tool_audio",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::ImageResizeNotice,
+        audience: Audience::General,
         key: "image_resize_notice",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::UnifiedImageBudget,
+        audience: Audience::General,
         key: "unified_image_budget",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::SafeImageDecoder,
+        audience: Audience::General,
         key: "safe_image_decoder",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::ResizeAllImages,
+        audience: Audience::General,
         key: "resize_all_images",
         stage: Stage::Removed,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::ItemIds,
+        audience: Audience::General,
         key: "item_ids",
         stage: Stage::Removed,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::ConcurrentReasoningSummaries,
+        audience: Audience::General,
         key: "concurrent_reasoning_summaries",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::OutputTokenReplay,
+        audience: Audience::General,
         key: "output_token_replay",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::SkillMcpDependencyInstall,
+        audience: Audience::General,
         key: "skill_mcp_dependency_install",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::OmitSkillDescriptions,
+        audience: Audience::General,
         key: "omit_skill_descriptions",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::CompressSkillPaths,
+        audience: Audience::General,
         key: "compress_skill_paths",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::HostSkillsRead,
+        audience: Audience::General,
         key: "host_skills_read",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::PathlessHostSkills,
+        audience: Audience::General,
         key: "pathless_host_skills",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::SkillSearch,
+        audience: Audience::General,
         key: "skill_search",
         stage: Stage::Removed,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::SkillCatalogDeltas,
+        audience: Audience::General,
         key: "skill_catalog_deltas",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::SkillEnvVarDependencyPrompt,
+        audience: Audience::General,
         key: "skill_env_var_dependency_prompt",
         stage: Stage::Removed,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::MentionsV2,
+        audience: Audience::General,
         key: "mentions_v2",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::Steer,
+        audience: Audience::General,
         key: "steer",
         stage: Stage::Removed,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::DefaultModeRequestUserInput,
+        audience: Audience::General,
         key: "default_mode_request_user_input",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::SendAsyncMessage,
+        audience: Audience::General,
         key: "send_async_message",
         stage: Stage::Removed,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::SendMessageToUserAsync,
+        audience: Audience::General,
         key: "send_message_to_user_async",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::DeferAsyncUserMessaging,
+        audience: Audience::General,
         key: "defer_async_user_messaging",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::TerminalVisualizationInstructions,
+        audience: Audience::General,
         key: "terminal_visualization_instructions",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::GuardianApproval,
+        audience: Audience::General,
         key: "guardian_approval",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::GuardianAudioTranscription,
+        audience: Audience::General,
         key: "guardian_audio_transcription",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::GuardianIncludeAdditionalContext,
+        audience: Audience::General,
         key: "guardian_include_additional_context",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::GuardianRecordedItems,
+        audience: Audience::General,
         key: "guardian_recorded_items",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::GuardianThreadContext,
+        audience: Audience::General,
         key: "guardianv2.thread_context",
         stage: Stage::Removed,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::GuardianReuseParentCompaction,
+        audience: Audience::General,
         key: "guardian_reuse_parent_compaction",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::GuardianRootHandoffContext,
+        audience: Audience::General,
         key: "guardian_root_handoff_context",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::GuardianNativeMultiAgentHistory,
+        audience: Audience::General,
         key: "guardian_native_multi_agent_history",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::GuardianNativeActionFraming,
+        audience: Audience::General,
         key: "guardian_native_action_framing",
         stage: Stage::Removed,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::GuardianNestedApprovalContext,
+        audience: Audience::General,
         key: "guardian_nested_approval_context",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::GuardianEnhancedNodeReplTranscripts,
+        audience: Audience::General,
         key: "guardian_enhanced_node_repl_transcripts",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::GuardianNodeReplTranscriptImages,
+        audience: Audience::General,
         key: "guardian_node_repl_transcript_images",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::GuardianTrustOrchestratorConnectors,
+        audience: Audience::General,
         key: "guardian_trust_orchestrator_connectors",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::GuardianConversationHistoryTools,
+        audience: Audience::General,
         key: "guardian_conversation_history_tools",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::GuardianDenialReconsideration,
+        audience: Audience::General,
         key: "guardian_denial_reconsideration",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::GuardianV2,
+        audience: Audience::General,
         key: "guardianv2",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::GuardianV2DecisionsComparison,
+        audience: Audience::General,
         key: "guardianv2_decisions_comparison",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::GuardianV3,
+        audience: Audience::General,
         key: "guardianv3",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::GuardianV3Shadow,
+        audience: Audience::General,
         key: "guardianv3.shadow_enabled",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::GuardianExt,
+        audience: Audience::General,
         key: "guardian_ext",
         stage: Stage::Removed,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::Goals,
+        audience: Audience::General,
         key: "goals",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::DeferGoalTools,
+        audience: Audience::General,
         key: "defer_goal_tools",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::TokenBudget,
+        audience: Audience::General,
         key: "token_budget",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::ContextManagement,
+        audience: Audience::General,
         key: "context_management",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::RolloutBudget,
+        audience: Audience::General,
         key: "rollout_budget",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::ReasoningEffortOverride,
+        audience: Audience::General,
         key: "reasoning_effort_override",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::TuiDots,
+        audience: Audience::General,
         key: "tui_dots",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::CurrentTimeReminder,
+        audience: Audience::General,
         key: "current_time_reminder",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::DeferCurrentTimeTool,
+        audience: Audience::General,
         key: "defer_current_time_tool",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::UtcEnvironmentDate,
+        audience: Audience::General,
         key: "utc_environment_date",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::NonfatalClockReadErrors,
+        audience: Audience::General,
         key: "nonfatal_clock_read_errors",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::CollaborationModes,
+        audience: Audience::General,
         key: "collaboration_modes",
         stage: Stage::Removed,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::ToolCallMcpElicitation,
+        audience: Audience::General,
         key: "tool_call_mcp_elicitation",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::AuthElicitation,
+        audience: Audience::General,
         key: "auth_elicitation",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::BedrockSetupWizard,
+        audience: Audience::General,
         key: "bedrock_setup_wizard",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::GcpSetupWizard,
+        audience: Audience::General,
         key: "gcp_setup_wizard",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::GatewaySetupWizard,
+        audience: Audience::General,
         key: "gateway_setup_wizard",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::Personality,
+        audience: Audience::General,
         key: "personality",
         stage: Stage::Removed,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::Artifact,
+        audience: Audience::General,
         key: "artifact",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::FastMode,
+        audience: Audience::General,
         key: "fast_mode",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::UltrafastMode,
+        audience: Audience::General,
         key: "ultrafast_mode",
         stage: Stage::Stable,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::StepModelSwitching,
+        audience: Audience::General,
         key: "step_model_switching",
         stage: Stage::UnderDevelopment,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::RealtimeConversation,
+        audience: Audience::General,
         key: "realtime_conversation",
         stage: Stage::Removed,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::RemoteControl,
+        audience: Audience::General,
         key: "remote_control",
         stage: Stage::Removed,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::ImageDetailOriginal,
+        audience: Audience::General,
         key: "image_detail_original",
         stage: Stage::Removed,
         default_enabled: false,
     },
     FeatureSpec {
         id: Feature::TuiAppServer,
+        audience: Audience::General,
         key: "tui_app_server",
         stage: Stage::Removed,
         default_enabled: true,
     },
     FeatureSpec {
         id: Feature::PreventIdleSleep,
+        audience: Audience::General,
         key: "prevent_idle_sleep",
         stage: if cfg!(any(
             target_os = "macos",
```

### codex-rs/otel/src/provider.rs — otel-helper-start

```diff
--- rust-v0.179.0/codex-rs/otel/src/provider.rs
+++ rust-v0.180.0/codex-rs/otel/src/provider.rs
@@ -264,13 +264,13 @@
         }
 
         // Provider setup installs process-global OTEL state that cannot be
-        // rolled back. Validate trace metadata before any setup path can
-        // mutate those globals, and keep span attribute checks aligned with
-        // config loading when traces are exported.
+        // rolled back. Validate configured metadata before any setup path can
+        // mutate those globals, keeping checks aligned with config loading.
         if trace_enabled {
             crate::config::validate_span_attributes(&settings.span_attributes)?;
         }
         crate::trace_context::validate_tracestate_entries(&settings.tracestate)?;
+        crate::validate_resource_attributes(&settings.resource_attributes)?;
 
         let helper_config = settings
             .headers_helper
```

### codex-rs/protocol/src/protocol.rs — approval, sandbox

```diff
--- rust-v0.179.0/codex-rs/protocol/src/protocol.rs
+++ rust-v0.180.0/codex-rs/protocol/src/protocol.rs
@@ -11,6 +11,7 @@
 use std::path::Path;
 use std::path::PathBuf;
 use std::str::FromStr;
+use std::sync::Arc;
 use std::time::Duration;
 use std::time::SystemTime;
 
@@ -38,6 +39,7 @@
 use crate::error::Result as CodexResult;
 use crate::items::AgentMessageDelivery;
 use crate::items::AsyncUserInputQuestion;
+use crate::items::MessageFileEnvironment;
 use crate::items::TurnItem;
 use crate::mcp::CallToolResult;
 use crate::mcp::RequestId;
@@ -1644,6 +1646,9 @@
 
     McpToolCallBegin(McpToolCallBeginEvent),
 
+    /// Transient progress for an existing MCP tool call.
+    McpToolCallProgress(McpToolCallProgressEvent),
+
     McpToolCallEnd(McpToolCallEndEvent),
 
     WebSearchBegin(WebSearchBeginEvent),
@@ -2956,6 +2961,9 @@
     #[serde(default, skip_serializing_if = "Option::is_none")]
     #[ts(optional)]
     pub questions: Option<Vec<AsyncUserInputQuestion>>,
+    #[serde(default, skip_serializing_if = "Option::is_none")]
+    #[ts(optional)]
+    pub file_environment: Option<MessageFileEnvironment>,
 }
 
 #[derive(Debug, Clone, Copy, Deserialize, Serialize, PartialEq, Eq, JsonSchema, TS)]
@@ -2983,7 +2991,7 @@
     /// to replay in legacy UI history events and correspond to images sent to
     /// the model.
     #[serde(skip_serializing_if = "Option::is_none")]
-    pub images: Option<Vec<String>>,
+    pub images: Option<Vec<Arc<str>>>,
     /// Detail hints for `images`, indexed in parallel. Missing entries imply
     /// default image detail behavior.
     #[serde(default, skip_serializing_if = "Vec::is_empty")]
@@ -3176,6 +3184,13 @@
     #[serde(default, skip_serializing_if = "Option::is_none")]
     #[ts(optional)]
     pub read_only_hint: Option<bool>,
+}
+
+#[derive(Debug, Clone, Deserialize, Serialize, JsonSchema, TS, PartialEq)]
+pub struct McpToolCallProgressEvent {
+    pub call_id: String,
+    pub turn_id: String,
+    pub message: String,
 }
 
 #[derive(Debug, Clone, Deserialize, Serialize, JsonSchema, TS, PartialEq)]
@@ -5918,7 +5933,7 @@
                 id: "ig-1".into(),
                 status: "in_progress".into(),
                 revised_prompt: None,
-                result: String::new(),
+                result: Arc::default(),
                 saved_path: None,
             }),
             started_at_ms: 0,
@@ -6045,7 +6060,7 @@
                 assert_eq!(
                     event.image,
                     GeneratedImageRef::Inline {
-                        result: "Zm9v".to_string(),
+                        result: Arc::from("Zm9v"),
                     }
                 );
                 assert_eq!(
@@ -6594,7 +6609,7 @@
         assert_eq!(event.message, "hello");
         assert_eq!(
             event.images,
-            Some(vec!["https://example.com/image.png".to_string()])
+            Some(vec![Arc::from("https://example.com/image.png")])
         );
         assert_eq!(event.image_details, Vec::<Option<ImageDetail>>::new());
         assert_eq!(event.file_ids, None);
@@ -6616,7 +6631,7 @@
         let mut item = UserMessageItem::new(&[
             crate::user_input::UserInput::Image {
                 image: crate::models::ImageReference::Inline {
-                    image_url: "https://example.com/first.png".to_string(),
+                    image_url: Arc::from("https://example.com/first.png"),
                 },
                 detail: Some(ImageDetail::Original),
             },
@@ -6628,7 +6643,7 @@
             },
             crate::user_input::UserInput::Image {
                 image: crate::models::ImageReference::Inline {
-                    image_url: "https://example.com/second.png".to_string(),
+                    image_url: Arc::from("https://example.com/second.png"),
                 },
                 detail: None,
             },
@@ -6660,8 +6675,8 @@
         assert_eq!(
             event.images,
             Some(vec![
-                "https://example.com/first.png".to_string(),
-                "https://example.com/second.png".to_string(),
+                Arc::from("https://example.com/first.png"),
+                Arc::from("https://example.com/second.png"),
             ])
         );
         assert_eq!(event.client_id, Some("client-message-1".to_string()));
```

### Configuration fields

[Schema at this release](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/core/config.schema.json)

- Added: `features.guardianv3.shadow_variant_split`
- Added: `features.guardianv3.shadow_variant_split.dedicated_turn`
- Added: `features.guardianv3.shadow_variant_split.persistent`
- Removed: `features.incremental_tools_legacy_gcp`
- Added: `features.mcp_direct_call_mixed_output`
- Added: `features.rollout_image_blobs`
- Added: `otel.resource_attributes`
- Added: `otel.resource_attributes.*`
- Added: `profiles.*.features.guardianv3.shadow_variant_split`
- Added: `profiles.*.features.guardianv3.shadow_variant_split.dedicated_turn`
- Added: `profiles.*.features.guardianv3.shadow_variant_split.persistent`
- Removed: `profiles.*.features.incremental_tools_legacy_gcp`
- Added: `profiles.*.features.mcp_direct_call_mixed_output`
- Added: `profiles.*.features.rollout_image_blobs`
- Added: `profiles.*.tools.image_generation`
- Added: `profiles.*.tools.image_generation.storage`
- Added: `tools.image_generation`
- Added: `tools.image_generation.storage`
