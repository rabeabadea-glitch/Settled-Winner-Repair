theory Regions
  imports Main
begin

text \<open>Machine-checked versions of the region facts in Chapter 4 of the thesis:
  the properties of Equation 4.7, Proposition 4.4, Proposition 4.5 and Proposition 4.7.
  A rule region is modelled as a set of requests.\<close>

section \<open>Equation 4.7: subtracting the winner from the loser\<close>

lemma loser_gains_nothing: "Dl - Dw \<subseteq> Dl"
  by blast

lemma narrowed_pair_disjoint: "(Dl - Dw) \<inter> Dw = {}"
  by blast

lemma removed_part_inside_winner: "Dl - (Dl - Dw) \<subseteq> Dw"
  by blast

lemma no_new_overlap_with_third_rule:
  "(Dl - Dw) \<inter> Dx \<noteq> {} \<Longrightarrow> Dl \<inter> Dx \<noteq> {}"
  by blast

section \<open>Proposition 4.4: least removal for a fixed winner\<close>

theorem least_removal:
  assumes "X \<subseteq> Dl" and "X \<inter> Dw = {}"
  shows "X \<subseteq> Dl - Dw"
  using assms by blast

text \<open>Equivalently, \<open>Dl - Dw\<close> is the largest subregion of \<open>Dl\<close> that is disjoint from \<open>Dw\<close>.\<close>

theorem least_removal_greatest:
  "Dl - Dw \<subseteq> Dl \<and> (Dl - Dw) \<inter> Dw = {} \<and>
   (\<forall>X. X \<subseteq> Dl \<and> X \<inter> Dw = {} \<longrightarrow> X \<subseteq> Dl - Dw)"
  by blast

section \<open>Proposition 4.5: violation regions never grow\<close>

text \<open>\<open>B i\<close> is a requirement's violation region in the i-th state of the transaction.
  Each accepted step is checked to satisfy \<open>B (Suc i) \<subseteq> B i\<close>.\<close>

theorem violations_never_grow:
  assumes step: "\<And>i. i < n \<Longrightarrow> B (Suc i) \<subseteq> B i"
  shows "B n \<subseteq> B 0"
  using step
proof (induction n)
  case 0
  show ?case by simp
next
  case (Suc n)
  have "B n \<subseteq> B 0"
    using Suc.IH Suc.prems by simp
  moreover have "B (Suc n) \<subseteq> B n"
    using Suc.prems by simp
  ultimately show ?case by blast
qed

section \<open>Proposition 4.7: forced retirement blocks checked repair\<close>

datatype effect = Permit | Deny
datatype decision = DPermit | DDeny | DConflict | DNotApplicable

definition dec_of :: "effect \<Rightarrow> decision" where
  "dec_of e = (case e of Permit \<Rightarrow> DPermit | Deny \<Rightarrow> DDeny)"

text \<open>The diagnostic result of a policy whose rules \<open>Rs\<close> have effects \<open>eff\<close> and regions \<open>D\<close>.\<close>

definition diag :: "'i set \<Rightarrow> ('i \<Rightarrow> effect) \<Rightarrow> ('i \<Rightarrow> 'r set) \<Rightarrow> 'r \<Rightarrow> decision" where
  "diag Rs eff D q =
     (let p = (\<exists>i\<in>Rs. eff i = Permit \<and> q \<in> D i);
          d = (\<exists>i\<in>Rs. eff i = Deny \<and> q \<in> D i)
      in if p \<and> d then DConflict else if p then DPermit else if d then DDeny else DNotApplicable)"

text \<open>A rule is forced to retire for target \<open>T\<close> when its region is nonempty and every
  request in it has a target different from the rule's effect.\<close>

definition forced :: "('r \<Rightarrow> decision) \<Rightarrow> effect \<Rightarrow> 'r set \<Rightarrow> bool" where
  "forced T e Di \<longleftrightarrow> Di \<noteq> {} \<and> (\<forall>q\<in>Di. T q \<noteq> dec_of e)"

lemma diag_at_rule:
  assumes "i \<in> Rs" and "q \<in> D i"
  shows "diag Rs eff D q = dec_of (eff i) \<or> diag Rs eff D q = DConflict"
  using assms by (cases "eff i") (auto simp: diag_def dec_of_def Let_def)

text \<open>The checked transaction only narrows rules (\<open>D' i \<subseteq> D i\<close>) and never empties one
  (\<open>D' i \<noteq> {}\<close>). A target never asks for Conflict. Then no output meets the target on the
  valid requests \<open>V\<close>.\<close>

theorem forced_retirement_blocks_checked_repair:
  assumes rule: "i \<in> Rs"
    and forced: "forced T (eff i) (D i)"
    and narrowed: "D' i \<subseteq> D i"
    and nonempty: "D' i \<noteq> {}"
    and valid: "D' i \<subseteq> V"
    and no_conflict_target: "\<forall>q. T q \<noteq> DConflict"
  shows "\<not> (\<forall>q\<in>V. diag Rs eff D' q = T q)"
proof
  assume meets: "\<forall>q\<in>V. diag Rs eff D' q = T q"
  obtain q where q: "q \<in> D' i"
    using nonempty by blast
  then have "q \<in> D i" and "q \<in> V"
    using narrowed valid by blast+
  then have target: "T q \<noteq> dec_of (eff i)"
    using forced by (simp add: forced_def)
  have "diag Rs eff D' q = dec_of (eff i) \<or> diag Rs eff D' q = DConflict"
    using diag_at_rule[where D = D', OF rule q] .
  then show False
    using meets \<open>q \<in> V\<close> target no_conflict_target by metis
qed

end
