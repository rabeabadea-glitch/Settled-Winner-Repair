theory Settled
  imports Regions
begin

text \<open>Machine-checked version of Proposition 4.6 (settled-winner selection) of the thesis,
  plus the fact behind wording fix C: when the choices come from a strict partial order on
  sources, a settled winner always exists, so line 15 of Algorithm 2 never refuses.

  Modelling choices:
  \<^item> A state gives every rule its region (a set of requests). An edit of the pair \<open>(w, l)\<close>
    replaces the region of \<open>l\<close> by \<open>D(l) - D(w)\<close> (Equation 4.7).
  \<^item> A pair is satisfiable when the two regions overlap. By Theorem 4.1 this is what a
    SAT answer means; timeouts are not modelled, as part (c) of the proposition assumes.
  \<^item> \<open>auth w l\<close> is the authorized direction "w wins against l". It is only assumed to
    agree with a strict partial order on sources, so the results also hold when Auth is
    a subset of the order-induced choices.\<close>

section \<open>Settled-winner steps\<close>

locale settled =
  fixes rules :: "'i set"
    and src :: "'i \<Rightarrow> 's"
    and eff :: "'i \<Rightarrow> effect"
    and higher :: "'s \<Rightarrow> 's \<Rightarrow> bool"
    and auth :: "'i \<Rightarrow> 'i \<Rightarrow> bool"
  assumes finite_rules: "finite rules"
    and higher_irrefl: "\<not> higher s s"
    and higher_trans: "higher s t \<Longrightarrow> higher t u \<Longrightarrow> higher s u"
    and auth_order: "auth w l \<Longrightarrow> higher (src w) (src l)"
    and auth_rules: "auth w l \<Longrightarrow> w \<in> rules \<and> l \<in> rules"
    and auth_effects: "auth w l \<Longrightarrow> eff w \<noteq> eff l"
begin

definition sat :: "('i \<Rightarrow> 'r set) \<Rightarrow> ('i \<times> 'i) set" where
  "sat S = {(w, l). auth w l \<and> S w \<inter> S l \<noteq> {}}"

definition open_losers :: "('i \<Rightarrow> 'r set) \<Rightarrow> 'i set" where
  "open_losers S = snd ` sat S"

definition settled_pairs :: "('i \<Rightarrow> 'r set) \<Rightarrow> ('i \<times> 'i) set" where
  "settled_pairs S = {p \<in> sat S. fst p \<notin> open_losers S}"

definition edit :: "('i \<Rightarrow> 'r set) \<Rightarrow> 'i \<times> 'i \<Rightarrow> 'i \<Rightarrow> 'r set" where
  "edit S p = S(snd p := S (snd p) - S (fst p))"

text \<open>One step of settled-winner selection, with any tie-break.\<close>

definition sstep :: "('i \<Rightarrow> 'r set) \<Rightarrow> ('i \<Rightarrow> 'r set) \<Rightarrow> bool" where
  "sstep S S' \<longleftrightarrow> (\<exists>p \<in> settled_pairs S. S' = edit S p)"

lemma auth_irrefl: "auth w l \<Longrightarrow> w \<noteq> l"
  using auth_order higher_irrefl by blast

lemma edit_narrows: "edit S p x \<subseteq> S x"
  by (auto simp: edit_def)

lemma sstep_narrows: "sstep S S' \<Longrightarrow> S' x \<subseteq> S x"
  by (auto simp: sstep_def edit_def split: if_splits)

lemma sat_mono: "(\<And>x. S' x \<subseteq> S x) \<Longrightarrow> sat S' \<subseteq> sat S"
  unfolding sat_def by blast

lemma open_losers_mono: "(\<And>x. S' x \<subseteq> S x) \<Longrightarrow> open_losers S' \<subseteq> open_losers S"
  unfolding open_losers_def using sat_mono by (meson image_mono)

subsection \<open>Part (a): a winner is never changed again\<close>

lemma settled_stays:
  assumes "sstep\<^sup>*\<^sup>* S S'" and "w \<notin> open_losers S"
  shows "S' w = S w \<and> w \<notin> open_losers S'"
  using assms(1)
proof (induction rule: rtranclp_induct)
  case base
  then show ?case using assms(2) by simp
next
  case (step y z)
  from step.hyps(2) obtain p where p: "p \<in> settled_pairs y" "z = edit y p"
    by (auto simp: sstep_def)
  have "p \<in> sat y" using p(1) by (simp add: settled_pairs_def)
  then have "snd p \<in> open_losers y" by (simp add: open_losers_def)
  then have "snd p \<noteq> w" using step.IH by blast
  then have "z w = y w" using p(2) by (auto simp: edit_def)
  moreover have "open_losers z \<subseteq> open_losers y"
    by (rule open_losers_mono) (rule sstep_narrows[OF step.hyps(2)])
  ultimately show ?case using step.IH by blast
qed

theorem winner_never_changes:
  assumes chosen: "(w, l) \<in> settled_pairs S"
    and later: "sstep\<^sup>*\<^sup>* (edit S (w, l)) S'"
  shows "S' w = S w"
proof -
  have w_open: "w \<notin> open_losers S" using chosen by (simp add: settled_pairs_def)
  have "auth w l" using chosen by (simp add: settled_pairs_def sat_def)
  then have neq: "w \<noteq> l" by (rule auth_irrefl)
  have "open_losers (edit S (w, l)) \<subseteq> open_losers S"
    by (rule open_losers_mono) (rule edit_narrows)
  then have "w \<notin> open_losers (edit S (w, l))" using w_open by blast
  then have "S' w = edit S (w, l) w" using settled_stays[OF later] by blast
  also have "\<dots> = S w" using neq by (simp add: edit_def)
  finally show ?thesis .
qed

subsection \<open>Part (b): accepted regions satisfy Equation 4.10\<close>

definition closed_form_inv :: "('i \<Rightarrow> 'r set) \<Rightarrow> ('i \<Rightarrow> 'r set) \<Rightarrow> bool" where
  "closed_form_inv S0 S \<longleftrightarrow>
     (\<forall>l. \<exists>E. E \<subseteq> {w. auth w l} \<and> (\<forall>w\<in>E. w \<notin> open_losers S) \<and> S l = S0 l - \<Union>(S ` E))"

lemma inv_start: "closed_form_inv S0 S0"
  unfolding closed_form_inv_def by (intro allI exI[of _ "{}"]) simp

lemma inv_step:
  assumes inv: "closed_form_inv S0 S" and step: "sstep S S'"
  shows "closed_form_inv S0 S'"
  unfolding closed_form_inv_def
proof
  fix l
  from step obtain w k where wk: "(w, k) \<in> settled_pairs S" and S': "S' = edit S (w, k)"
    by (auto simp: sstep_def)
  have wk_sat: "(w, k) \<in> sat S" and w_open: "w \<notin> open_losers S"
    using wk by (simp_all add: settled_pairs_def)
  have auth_wk: "auth w k" using wk_sat by (simp add: sat_def)
  have k_open: "k \<in> open_losers S"
    using wk_sat unfolding open_losers_def by (metis imageI snd_conv)
  have open_mono: "open_losers S' \<subseteq> open_losers S"
    unfolding S' by (rule open_losers_mono) (rule edit_narrows)
  have S'w: "S' w = S w" using S' auth_irrefl[OF auth_wk] by (simp add: edit_def)
  from inv have "\<exists>E. E \<subseteq> {v. auth v l} \<and> (\<forall>v\<in>E. v \<notin> open_losers S) \<and> S l = S0 l - \<Union>(S ` E)"
    unfolding closed_form_inv_def by (rule spec)
  then obtain E where E0: "E \<subseteq> {v. auth v l} \<and> (\<forall>v\<in>E. v \<notin> open_losers S) \<and> S l = S0 l - \<Union>(S ` E)" ..
  note E = E0[THEN conjunct1] E0[THEN conjunct2, THEN conjunct1] E0[THEN conjunct2, THEN conjunct2]
  have same: "S' v = S v" if "v \<in> E" for v
  proof -
    have "v \<noteq> k" using that E(2) k_open by blast
    then show ?thesis using S' by (simp add: edit_def)
  qed
  then have img: "S' ` E = S ` E" by auto
  have E_open: "\<forall>v\<in>E. v \<notin> open_losers S'" using E(2) open_mono by blast
  show "\<exists>E. E \<subseteq> {v. auth v l} \<and> (\<forall>v\<in>E. v \<notin> open_losers S') \<and> S' l = S0 l - \<Union>(S' ` E)"
  proof (cases "l = k")
    case True
    have "S' l = S l - S w" using S' True by (simp add: edit_def)
    then have "S' l = S0 l - \<Union>(S' ` insert w E)"
      using E(3) img S'w by auto
    moreover have "insert w E \<subseteq> {v. auth v l}" using E(1) auth_wk True by blast
    moreover have "\<forall>v\<in>insert w E. v \<notin> open_losers S'" using E_open w_open open_mono by blast
    ultimately show ?thesis by blast
  next
    case False
    then have "S' l = S l" using S' by (simp add: edit_def)
    then have "S' l = S0 l - \<Union>(S' ` E)" using E(3) img by simp
    then show ?thesis using E(1) E_open by blast
  qed
qed

lemma inv_reach: "sstep\<^sup>*\<^sup>* S0 S \<Longrightarrow> closed_form_inv S0 S"
proof (induction rule: rtranclp_induct)
  case base
  then show ?case by (rule inv_start)
next
  case (step y z)
  then show ?case using inv_step by blast
qed

text \<open>Equation 4.10: if no authorized pair overlaps any more, every final region is the
  original region minus the union of the final regions of all winners authorized
  against it.\<close>

theorem closed_form:
  assumes reach: "sstep\<^sup>*\<^sup>* S0 S" and finished: "sat S = {}"
  shows "S l = S0 l - \<Union>(S ` {w. auth w l})"
proof -
  have "\<exists>E. E \<subseteq> {w. auth w l} \<and> (\<forall>v\<in>E. v \<notin> open_losers S) \<and> S l = S0 l - \<Union>(S ` E)"
    using inv_reach[OF reach] unfolding closed_form_inv_def by (rule spec)
  then obtain E where E0: "E \<subseteq> {w. auth w l} \<and> (\<forall>v\<in>E. v \<notin> open_losers S) \<and> S l = S0 l - \<Union>(S ` E)" ..
  note E = E0[THEN conjunct1] E0[THEN conjunct2, THEN conjunct2]
  have disj: "S w \<inter> S l = {}" if "auth w l" for w
    using finished that unfolding sat_def by blast
  show ?thesis
  proof
    show "S l \<subseteq> S0 l - \<Union>(S ` {w. auth w l})" using E(2) disj by blast
    show "S0 l - \<Union>(S ` {w. auth w l}) \<subseteq> S l" using E by blast
  qed
qed

subsection \<open>Equation 4.10 has exactly one solution\<close>

definition auth_rel :: "('i \<times> 'i) set" where
  "auth_rel = {(w, l). auth w l}"

lemma auth_rel_trancl: "(a, b) \<in> auth_rel\<^sup>+ \<Longrightarrow> higher (src a) (src b)"
proof (induction rule: trancl_induct)
  case (base y)
  then show ?case by (simp add: auth_rel_def auth_order)
next
  case (step y z)
  then have "higher (src y) (src z)" by (simp add: auth_rel_def auth_order)
  then show ?case using step.IH higher_trans by blast
qed

lemma wf_auth: "wf auth_rel"
proof (rule finite_acyclic_wf)
  have "auth_rel \<subseteq> rules \<times> rules" using auth_rules by (auto simp: auth_rel_def)
  moreover have "finite (rules \<times> rules)" using finite_rules by simp
  ultimately show "finite auth_rel" by (rule finite_subset)
  show "acyclic auth_rel"
    unfolding acyclic_def using auth_rel_trancl higher_irrefl by blast
qed

definition eq_4_10 :: "('i \<Rightarrow> 'r set) \<Rightarrow> ('i \<Rightarrow> 'r set) \<Rightarrow> bool" where
  "eq_4_10 S0 X \<longleftrightarrow> (\<forall>l\<in>rules. X l = S0 l - \<Union>(X ` {w. auth w l}))"

theorem eq_4_10_unique:
  assumes X: "eq_4_10 S0 X" and Y: "eq_4_10 S0 Y"
  shows "\<forall>l\<in>rules. X l = Y l"
proof
  fix l :: 'i
  have "l \<in> rules \<longrightarrow> X l = Y l"
  proof (induction l rule: wf_induct[OF wf_auth])
    case (1 l)
    show ?case
    proof
      assume l: "l \<in> rules"
      have "X w = Y w" if "auth w l" for w
        using 1 that auth_rules[OF that] by (simp add: auth_rel_def)
      then have "X ` {w. auth w l} = Y ` {w. auth w l}" by auto
      then show "X l = Y l" using X Y l by (simp add: eq_4_10_def)
    qed
  qed
  then show "l \<in> rules \<Longrightarrow> X l = Y l" by blast
qed

text \<open>Consequence of (b): every run that ends with no overlapping authorized pair reaches
  the same regions, whatever order the settled edits were made in.\<close>

corollary accepted_regions_unique:
  assumes "sstep\<^sup>*\<^sup>* S0 S1" "sat S1 = {}" and "sstep\<^sup>*\<^sup>* S0 S2" "sat S2 = {}"
  shows "S1 = S2"
proof (rule ext)
  fix l
  show "S1 l = S2 l"
  proof (cases "l \<in> rules")
    case True
    have "eq_4_10 S0 S1" unfolding eq_4_10_def by (intro ballI closed_form[OF assms(1,2)])
    moreover have "eq_4_10 S0 S2" unfolding eq_4_10_def by (intro ballI closed_form[OF assms(3,4)])
    ultimately show ?thesis using eq_4_10_unique True by blast
  next
    case False
    then have e: "{w. auth w l} = {}" using auth_rules by blast
    have "S1 l = S0 l" using closed_form[OF assms(1,2), of l] unfolding e by simp
    moreover have "S2 l = S0 l" using closed_form[OF assms(3,4), of l] unfolding e by simp
    ultimately show ?thesis by simp
  qed
qed

subsection \<open>A settled winner always exists (supports wording fix C)\<close>

theorem settled_pair_exists:
  assumes "sat S \<noteq> {}"
  shows "settled_pairs S \<noteq> {}"
proof -
  let ?W = "fst ` sat S"
  obtain w0 where "w0 \<in> ?W" using assms by blast
  from wf_auth[unfolded wf_eq_minimal, rule_format, OF this]
  obtain z where z: "z \<in> ?W" and minimal: "\<forall>y. (y, z) \<in> auth_rel \<longrightarrow> y \<notin> ?W"
    by blast
  from z obtain l where zl: "(z, l) \<in> sat S" by force
  have "z \<notin> open_losers S"
  proof
    assume "z \<in> open_losers S"
    then obtain y where yz: "(y, z) \<in> sat S" by (force simp: open_losers_def)
    then have "(y, z) \<in> auth_rel" by (simp add: sat_def auth_rel_def)
    moreover have "y \<in> ?W" using yz by force
    ultimately show False using minimal by blast
  qed
  then have "(z, l) \<in> settled_pairs S" using zl by (simp add: settled_pairs_def)
  then show ?thesis by blast
qed

end

section \<open>Part (c): Algorithm 2 in settled mode does not depend on the list order\<close>

datatype ('s, 'x) outcome =
    Accepted 's
  | FinalFail 'x
  | IterationLimit
  | NoDirection
  | CyclicDirections
  | RepeatedState
  | StepFail 'x

text \<open>Algorithm 2 with the settled selection rule, run on a rule list \<open>rs\<close>.
  \<^item> \<open>pick\<close> is the tie-break of line 16 (smallest winner id, then loser id). Any function
    of the candidate set that returns one of its elements is allowed.
  \<^item> \<open>step_check\<close> stands for the checks of lines 18 to 20 (fragment, empty loser, pair
    still overlapping, locality, violation regions) and \<open>final_check\<close> for line 6. They are
    left abstract, as functions of the rule set, the edit history and the states. They return
    \<open>None\<close> when the check passes and \<open>Some reason\<close> otherwise. This is the assumption
    of part (c) that the solver decides the same queries for every order of the list.
  \<^item> \<open>seen\<close> holds the states visited so far (line 2 and line 21).
  \<^item> The checks of line 1 (approval hash, requirement kinds, reachability) are not modelled.\<close>

locale transaction = settled rules src eff higher auth
  for rules :: "'i set" and src :: "'i \<Rightarrow> 's" and eff :: "'i \<Rightarrow> effect"
    and higher :: "'s \<Rightarrow> 's \<Rightarrow> bool" and auth :: "'i \<Rightarrow> 'i \<Rightarrow> bool" +
  fixes pick :: "('i \<times> 'i) set \<Rightarrow> 'i \<times> 'i"
    and final_check :: "'i set \<Rightarrow> ('i \<times> 'i) list \<Rightarrow> ('i \<Rightarrow> 'r set) \<Rightarrow> 'x option"
    and step_check :: "'i set \<Rightarrow> ('i \<times> 'i) list \<Rightarrow> ('i \<Rightarrow> 'r set) \<Rightarrow> ('i \<Rightarrow> 'r set) \<Rightarrow> 'x option"
  assumes pick_in: "finite X \<Longrightarrow> X \<noteq> {} \<Longrightarrow> pick X \<in> X"
begin

definition cross :: "'i \<Rightarrow> 'i \<Rightarrow> bool" where
  "cross a b \<longleftrightarrow> eff a \<noteq> eff b \<and> src a \<noteq> src b"

text \<open>Line 4: the satisfiable cross-source pairs, listed in rule-list order.\<close>

definition sat_rows :: "('i \<Rightarrow> 'r set) \<Rightarrow> 'i list \<Rightarrow> ('i \<times> 'i) list" where
  "sat_rows S rs = filter (\<lambda>(a, b). cross a b \<and> S a \<inter> S b \<noteq> {}) (List.product rs rs)"

text \<open>Line 9: the satisfiable pairs with an authorized direction, as (winner, loser).\<close>

definition auth_rows :: "('i \<Rightarrow> 'r set) \<Rightarrow> 'i list \<Rightarrow> ('i \<times> 'i) list" where
  "auth_rows S rs = filter (\<lambda>(w, l). auth w l \<and> S w \<inter> S l \<noteq> {}) (List.product rs rs)"

text \<open>Lines 13 and 14: the pairs whose winner is not a loser of any such pair.\<close>

definition settled_rows :: "('i \<Rightarrow> 'r set) \<Rightarrow> 'i list \<Rightarrow> ('i \<times> 'i) list" where
  "settled_rows S rs =
     filter (\<lambda>(w, l). w \<notin> set (map snd (auth_rows S rs))) (auth_rows S rs)"

definition final_outcome ::
    "'i set \<Rightarrow> ('i \<times> 'i) list \<Rightarrow> ('i \<Rightarrow> 'r set) \<Rightarrow> (('i \<Rightarrow> 'r set), 'x) outcome" where
  "final_outcome R hist S =
     (case final_check R hist S of None \<Rightarrow> Accepted S | Some x \<Rightarrow> FinalFail x)"

text \<open>\<open>run k rs hist seen S\<close> returns the edits made and the outcome. \<open>k\<close> is the number
  of edits still allowed and \<open>hist\<close> the edits made so far, newest first.\<close>

fun run :: "nat \<Rightarrow> 'i list \<Rightarrow> ('i \<times> 'i) list \<Rightarrow> ('i \<Rightarrow> 'r set) set \<Rightarrow> ('i \<Rightarrow> 'r set)
            \<Rightarrow> ('i \<times> 'i) list \<times> (('i \<Rightarrow> 'r set), 'x) outcome" where
  "run 0 rs hist seen S =
     (if sat_rows S rs = [] then ([], final_outcome (set rs) hist S) else ([], IterationLimit))"
| "run (Suc k) rs hist seen S =
     (if sat_rows S rs = [] then ([], final_outcome (set rs) hist S)
      else if auth_rows S rs = [] then ([], NoDirection)
      else if settled_rows S rs = [] then ([], CyclicDirections)
      else (let p = pick (set (settled_rows S rs)); S' = edit S p in
            if S' \<in> seen then ([p], RepeatedState)
            else (case step_check (set rs) (p # hist) S S' of
                    Some x \<Rightarrow> ([p], StepFail x)
                  | None \<Rightarrow> apfst (Cons p) (run k rs (p # hist) (insert S' seen) S'))))"

lemma set_sat_rows:
  "set (sat_rows S rs) = {(a, b). a \<in> set rs \<and> b \<in> set rs \<and> cross a b \<and> S a \<inter> S b \<noteq> {}}"
  by (auto simp: sat_rows_def)

lemma set_auth_rows:
  "set (auth_rows S rs) = {(w, l). w \<in> set rs \<and> l \<in> set rs \<and> auth w l \<and> S w \<inter> S l \<noteq> {}}"
  by (auto simp: auth_rows_def)

lemma set_settled_rows:
  "set (settled_rows S rs) = {p \<in> set (auth_rows S rs). fst p \<notin> snd ` set (auth_rows S rs)}"
  by (simp add: settled_rows_def case_prod_beta)

lemma rows_perm:
  assumes "set rs = set rs'"
  shows "set (sat_rows S rs) = set (sat_rows S rs')"
    and "set (auth_rows S rs) = set (auth_rows S rs')"
    and "set (settled_rows S rs) = set (settled_rows S rs')"
  using assms by (simp_all only: set_sat_rows set_auth_rows set_settled_rows)

lemma nil_perm:
  assumes "set rs = set rs'"
  shows "sat_rows S rs = [] \<longleftrightarrow> sat_rows S rs' = []"
    and "auth_rows S rs = [] \<longleftrightarrow> auth_rows S rs' = []"
    and "settled_rows S rs = [] \<longleftrightarrow> settled_rows S rs' = []"
  using rows_perm[OF assms] by (metis set_empty)+

text \<open>Part (c): two lists with the same rules, in any order (or with repeats), give the
  same edits in the same order and the same outcome, including the refusal reason.\<close>

theorem run_order_independent:
  assumes "set rs = set rs'"
  shows "run k rs hist seen S = run k rs' hist seen S"
proof (induction k arbitrary: hist seen S)
  case 0
  show ?case using assms nil_perm[OF assms] by simp
next
  case (Suc k)
  show ?case
    using assms nil_perm[OF assms, of S] rows_perm(3)[OF assms, of S] Suc.IH
    by (simp add: Let_def split: option.split)
qed

corollary order_independence:
  "set rs = set rs' \<Longrightarrow> run k rs [] {S0} S0 = run k rs' [] {S0} S0"
  by (rule run_order_independent)

subsection \<open>The runs of Algorithm 2 are settled-winner steps\<close>

lemma auth_rows_rules: "set rs = rules \<Longrightarrow> set (auth_rows S rs) = sat S"
  using auth_rules by (auto simp: set_auth_rows sat_def)

lemma settled_rows_rules: "set rs = rules \<Longrightarrow> set (settled_rows S rs) = settled_pairs S"
  using auth_rows_rules[of rs S]
  by (simp add: set_settled_rows settled_pairs_def open_losers_def)

lemma auth_cross: "auth w l \<Longrightarrow> cross w l"
  using auth_effects auth_order higher_irrefl unfolding cross_def by metis

lemma sat_rows_nil:
  assumes rs: "set rs = rules" and nil: "sat_rows S rs = []"
  shows "sat S = {}"
proof (rule ccontr)
  assume "sat S \<noteq> {}"
  then obtain w l where wl: "auth w l" "S w \<inter> S l \<noteq> {}" by (auto simp: sat_def)
  then have "(w, l) \<in> set (sat_rows S rs)"
    using auth_cross[OF wl(1)] auth_rules[OF wl(1)] rs by (simp add: set_sat_rows)
  then show False using nil by simp
qed

lemma picked_is_settled:
  assumes rs: "set rs = rules" and ne: "settled_rows S rs \<noteq> []"
  shows "pick (set (settled_rows S rs)) \<in> settled_pairs S"
proof -
  let ?X = "set (settled_rows S rs)"
  have "finite ?X" and "?X \<noteq> {}" using ne by simp_all
  then have "pick ?X \<in> ?X" by (rule pick_in)
  then show ?thesis using settled_rows_rules[OF rs] by simp
qed

text \<open>Every accepted run is a sequence of settled-winner steps that ends with no
  overlapping authorized pair, so parts (a) and (b) apply to it.\<close>

theorem run_accepted:
  assumes rs: "set rs = rules"
  shows "run k rs hist seen S = (es, Accepted Sf) \<Longrightarrow> sstep\<^sup>*\<^sup>* S Sf \<and> sat Sf = {}"
proof (induction k arbitrary: hist seen S es)
  case 0
  then have "sat_rows S rs = []" and "Sf = S"
    by (auto simp: final_outcome_def split: if_splits option.splits)
  then show ?case using sat_rows_nil[OF rs] by auto
next
  case (Suc k)
  show ?case
  proof (cases "sat_rows S rs = []")
    case True
    then have "Sf = S" using Suc.prems by (auto simp: final_outcome_def split: option.splits)
    then show ?thesis using True sat_rows_nil[OF rs] by auto
  next
    case False
    define p where "p = pick (set (settled_rows S rs))"
    define S' where "S' = edit S p"
    obtain es' out where r: "run k rs (p # hist) (insert S' seen) S' = (es', out)"
      by (cases "run k rs (p # hist) (insert S' seen) S'")
    have ne: "settled_rows S rs \<noteq> []" and out: "out = Accepted Sf"
      using Suc.prems False r unfolding p_def[symmetric] S'_def[symmetric]
      by (auto simp: Let_def p_def[symmetric] S'_def[symmetric] split: if_splits option.splits)
    have "sstep S S'"
      using picked_is_settled[OF rs ne] unfolding sstep_def S'_def p_def by blast
    moreover have "sstep\<^sup>*\<^sup>* S' Sf \<and> sat Sf = {}"
      using Suc.IH r out by blast
    ultimately show ?thesis by (meson converse_rtranclp_into_rtranclp)
  qed
qed

corollary run_accepted_closed_form:
  assumes "set rs = rules" and "run k rs hist seen S0 = (es, Accepted Sf)"
  shows "eq_4_10 S0 Sf"
proof -
  have reach: "sstep\<^sup>*\<^sup>* S0 Sf" and finished: "sat Sf = {}"
    using run_accepted[OF assms] by simp_all
  show ?thesis unfolding eq_4_10_def by (intro ballI closed_form[OF reach finished])
qed

corollary accepted_outcomes_agree:
  assumes "set rs = rules" and "set rs' = rules"
    and "run k rs [] {S0} S0 = (es, Accepted S1)"
    and "run k' rs' [] {S0} S0 = (es', Accepted S2)"
  shows "S1 = S2"
  using run_accepted[OF assms(1,3)] run_accepted[OF assms(2,4)] accepted_regions_unique by blast

text \<open>With an order on sources, line 15 never refuses (wording fix C).\<close>

theorem never_cyclic:
  assumes rs: "set rs = rules"
  shows "snd (run k rs hist seen S) \<noteq> CyclicDirections"
proof (induction k arbitrary: hist seen S)
  case 0
  show ?case by (simp add: final_outcome_def split: option.split)
next
  case (Suc k)
  have "auth_rows S rs \<noteq> [] \<Longrightarrow> settled_rows S rs \<noteq> []"
    using settled_pair_exists[of S] auth_rows_rules[OF rs, of S] settled_rows_rules[OF rs, of S]
    by (metis set_empty)
  then show ?case
    using Suc.IH by (auto simp: Let_def final_outcome_def split: option.split)
qed

end

section \<open>The three-rule example of Section 4.10\<close>

text \<open>Sources are ordered A above B above C (a smaller number is higher). Rule \<open>Ra\<close> of A
  denies x = 1, rule \<open>Rb\<close> of B permits x in {0, 1} and rule \<open>Rc\<close> of C denies x in {0, 1}.\<close>

datatype r3 = Ra | Rb | Rc

fun ex_src :: "r3 \<Rightarrow> nat" where
  "ex_src Ra = 0"
| "ex_src Rb = 1"
| "ex_src Rc = 2"

fun ex_eff :: "r3 \<Rightarrow> effect" where
  "ex_eff Rb = Permit"
| "ex_eff _ = Deny"

definition ex_auth :: "r3 \<Rightarrow> r3 \<Rightarrow> bool" where
  "ex_auth w l \<longleftrightarrow> ex_eff w \<noteq> ex_eff l \<and> ex_src w < ex_src l"

lemma r3_cases: "x \<in> {Ra, Rb, Rc}"
  by (cases x) auto

lemma ex_settled: "settled {Ra, Rb, Rc} ex_src ex_eff (<) ex_auth"
proof
  fix w l
  assume a: "ex_auth w l"
  show "ex_src w < ex_src l" using a by (simp add: ex_auth_def)
  show "w \<in> {Ra, Rb, Rc} \<and> l \<in> {Ra, Rb, Rc}" using r3_cases by blast
  show "ex_eff w \<noteq> ex_eff l" using a by (simp add: ex_auth_def)
qed auto

interpretation three_rules: settled "{Ra, Rb, Rc}" ex_src ex_eff "(<)" ex_auth
  by (rule ex_settled)

text \<open>Algorithm 2 for this example, with every check passing and any tie-break.\<close>

interpretation three_tx: transaction "{Ra, Rb, Rc}" ex_src ex_eff "(<)" ex_auth
    "\<lambda>X. SOME p. p \<in> X" "\<lambda>_ _ (_ :: r3 \<Rightarrow> nat set). (None :: unit option)"
    "\<lambda>_ _ (_ :: r3 \<Rightarrow> nat set) _. (None :: unit option)"
  by (rule transaction.intro[OF ex_settled]) (simp add: transaction_axioms_def some_in_eq)

lemma ex_auth_sets:
  "{w. ex_auth w Ra} = {}" "{w. ex_auth w Rb} = {Ra}" "{w. ex_auth w Rc} = {Rb}"
  by ((rule set_eqI, case_tac x); simp add: ex_auth_def)+

fun ex_start :: "r3 \<Rightarrow> nat set" where
  "ex_start Ra = {1}"
| "ex_start _ = {0, 1}"

fun ex_final :: "r3 \<Rightarrow> nat set" where
  "ex_final Rb = {0}"
| "ex_final _ = {1}"

lemma ex_final_solves: "three_rules.eq_4_10 ex_start ex_final"
  unfolding three_rules.eq_4_10_def
proof (intro ballI)
  fix l :: r3
  assume "l \<in> {Ra, Rb, Rc}"
  show "ex_final l = ex_start l - \<Union>(ex_final ` {w. ex_auth w l})"
    by (cases l) (auto simp: ex_auth_sets)
qed

text \<open>Whatever order the settled edits come in, an accepted run ends with Ra = {1},
  Rb = {0} and Rc = {1}: Permit at x = 0 and Deny at x = 1.\<close>

lemma three_rules_result:
  assumes "three_rules.sstep\<^sup>*\<^sup>* ex_start Sf" and "three_rules.sat Sf = {}"
  shows "Sf Ra = {1}" "Sf Rb = {0}" "Sf Rc = {1}"
proof -
  have "three_rules.eq_4_10 ex_start Sf"
    unfolding three_rules.eq_4_10_def by (intro ballI three_rules.closed_form[OF assms])
  then have "\<forall>l\<in>{Ra, Rb, Rc}. Sf l = ex_final l"
    using three_rules.eq_4_10_unique ex_final_solves by blast
  then show "Sf Ra = {1}" "Sf Rb = {0}" "Sf Rc = {1}" by simp_all
qed

text \<open>Every accepted run of Algorithm 2 on the three rules, listed in any order, ends with
  the same regions.\<close>

lemma three_rules_any_order:
  assumes "set rs = {Ra, Rb, Rc}"
    and "three_tx.run k rs [] {ex_start} ex_start = (es, Accepted Sf)"
  shows "Sf Ra = {1} \<and> Sf Rb = {0} \<and> Sf Rc = {1}"
proof -
  have reach: "three_rules.sstep\<^sup>*\<^sup>* ex_start Sf" and fin: "three_rules.sat Sf = {}"
    using three_tx.run_accepted[OF assms] by simp_all
  show ?thesis using three_rules_result[OF reach fin] by simp
qed

end
