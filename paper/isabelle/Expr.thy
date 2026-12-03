theory Expr
  imports Main
begin

text \<open>Machine-checked versions of Proposition 4.1 (expression preservation),
  Proposition 4.2 (witness decoding), Theorem 4.1 (conflict iff satisfiable) and
  Proposition 4.3 (sound pruning) of the thesis.

  Modelling choices:
  \<^item> A request gives every attribute one value. Values are Booleans, enumeration labels or
    integers (Section 4.1).
  \<^item> Conditions follow Equation 4.4. The k-ary connectives are written with binary
    \<open>Conj\<close> and \<open>Disj\<close>, which is how a k-ary connective is evaluated.
  \<^item> The coding of each attribute is any injective map whose image is an integer interval
    \<open>{lo a .. hi a}\<close>. This covers false/true as 0/1, enumerations on consecutive integers
    and integers left unchanged (Section 4.4).
  \<^item> A solver model is a total map from attributes to integers. This is the completed
    model that Proposition 4.2 asks for.\<close>

section \<open>Values, conditions and their meaning (Equations 4.1, 4.3, 4.4)\<close>

datatype val = VB bool | VE string | VI int

datatype cmp_op = Eq | Ne | Lt | Le | Gt | Ge

datatype 'a expr =
    Tru
  | Fls
  | Cmp 'a cmp_op val
  | Neg "'a expr"
  | Conj "'a expr" "'a expr"
  | Disj "'a expr" "'a expr"

fun sem_cmp :: "cmp_op \<Rightarrow> val \<Rightarrow> val \<Rightarrow> bool" where
  "sem_cmp Eq x c = (x = c)"
| "sem_cmp Ne x c = (x \<noteq> c)"
| "sem_cmp Lt (VI m) (VI n) = (m < n)"
| "sem_cmp Le (VI m) (VI n) = (m \<le> n)"
| "sem_cmp Gt (VI m) (VI n) = (m > n)"
| "sem_cmp Ge (VI m) (VI n) = (m \<ge> n)"
| "sem_cmp _ _ _ = False"

primrec eval :: "'a expr \<Rightarrow> ('a \<Rightarrow> val) \<Rightarrow> bool" where
  "eval Tru r = True"
| "eval Fls r = False"
| "eval (Cmp a k c) r = sem_cmp k (r a) c"
| "eval (Neg p) r = (\<not> eval p r)"
| "eval (Conj p q) r = (eval p r \<and> eval q r)"
| "eval (Disj p q) r = (eval p r \<or> eval q r)"

section \<open>The translated formulas over integers (Section 4.4)\<close>

datatype 'a zexpr =
    ZTru
  | ZFls
  | ZCmp 'a cmp_op int
  | ZNeg "'a zexpr"
  | ZConj "'a zexpr" "'a zexpr"
  | ZDisj "'a zexpr" "'a zexpr"

fun zcmp :: "cmp_op \<Rightarrow> int \<Rightarrow> int \<Rightarrow> bool" where
  "zcmp Eq m n = (m = n)"
| "zcmp Ne m n = (m \<noteq> n)"
| "zcmp Lt m n = (m < n)"
| "zcmp Le m n = (m \<le> n)"
| "zcmp Gt m n = (m > n)"
| "zcmp Ge m n = (m \<ge> n)"

primrec zeval :: "'a zexpr \<Rightarrow> ('a \<Rightarrow> int) \<Rightarrow> bool" where
  "zeval ZTru \<rho> = True"
| "zeval ZFls \<rho> = False"
| "zeval (ZCmp a k n) \<rho> = zcmp k (\<rho> a) n"
| "zeval (ZNeg p) \<rho> = (\<not> zeval p \<rho>)"
| "zeval (ZConj p q) \<rho> = (zeval p \<rho> \<and> zeval q \<rho>)"
| "zeval (ZDisj p q) \<rho> = (zeval p \<rho> \<or> zeval q \<rho>)"

section \<open>Proposition 4.3: sound pruning\<close>

text \<open>The necessary-equality filter collects the positive equalities at the top level of a
  condition or inside conjunctions, and nothing inside negation or disjunction.\<close>

fun eqs :: "'a expr \<Rightarrow> ('a \<times> val) set" where
  "eqs (Cmp a Eq c) = {(a, c)}"
| "eqs (Conj p q) = eqs p \<union> eqs q"
| "eqs _ = {}"

lemma eqs_necessary: "eval \<phi> r \<Longrightarrow> (a, c) \<in> eqs \<phi> \<Longrightarrow> r a = c"
  by (induction \<phi> rule: eqs.induct) auto

theorem sound_pruning:
  assumes "(a, c) \<in> eqs \<phi>1 \<union> eqs \<phi>2" and "(a, c') \<in> eqs \<phi>1 \<union> eqs \<phi>2" and "c \<noteq> c'"
  shows "\<not> (\<exists>r. eval \<phi>1 r \<and> eval \<phi>2 r)"
proof
  assume "\<exists>r. eval \<phi>1 r \<and> eval \<phi>2 r"
  then obtain r where r: "eval \<phi>1 r" "eval \<phi>2 r" by blast
  have "r a = c"
    using assms(1) r eqs_necessary[of \<phi>1 r a c] eqs_necessary[of \<phi>2 r a c] by blast
  moreover have "r a = c'"
    using assms(2) r eqs_necessary[of \<phi>1 r a c'] eqs_necessary[of \<phi>2 r a c'] by blast
  ultimately show False using assms(3) by simp
qed

section \<open>The coding of requests\<close>

locale encoding =
  fixes dom :: "'a \<Rightarrow> val set"
    and code :: "'a \<Rightarrow> val \<Rightarrow> int"
    and lo hi :: "'a \<Rightarrow> int"
    and isint :: "'a \<Rightarrow> bool"
  assumes code_inj: "inj_on (code a) (dom a)"
    and code_image: "code a ` dom a = {lo a .. hi a}"
    and int_dom: "isint a \<Longrightarrow> dom a \<subseteq> range VI"
    and int_code: "isint a \<Longrightarrow> VI n \<in> dom a \<Longrightarrow> code a (VI n) = n"
begin

text \<open>A supported condition compares an attribute with a constant from its domain, and order
  comparisons are allowed only on integer attributes (Section 4.2).\<close>

fun supported :: "'a expr \<Rightarrow> bool" where
  "supported (Cmp a k c) = (c \<in> dom a \<and> (k \<notin> {Eq, Ne} \<longrightarrow> isint a))"
| "supported (Neg p) = supported p"
| "supported (Conj p q) = (supported p \<and> supported q)"
| "supported (Disj p q) = (supported p \<and> supported q)"
| "supported _ = True"

definition typed :: "('a \<Rightarrow> val) \<Rightarrow> bool" where
  "typed r \<longleftrightarrow> (\<forall>a. r a \<in> dom a)"

definition enc :: "('a \<Rightarrow> val) \<Rightarrow> 'a \<Rightarrow> int" where
  "enc r = (\<lambda>a. code a (r a))"

primrec tau :: "'a expr \<Rightarrow> 'a zexpr" where
  "tau Tru = ZTru"
| "tau Fls = ZFls"
| "tau (Cmp a k c) = ZCmp a k (code a c)"
| "tau (Neg p) = ZNeg (tau p)"
| "tau (Conj p q) = ZConj (tau p) (tau q)"
| "tau (Disj p q) = ZDisj (tau p) (tau q)"

definition ranges :: "('a \<Rightarrow> int) \<Rightarrow> bool" where
  "ranges \<rho> \<longleftrightarrow> (\<forall>a. lo a \<le> \<rho> a \<and> \<rho> a \<le> hi a)"

definition dec :: "('a \<Rightarrow> int) \<Rightarrow> 'a \<Rightarrow> val" where
  "dec \<rho> = (\<lambda>a. inv_into (dom a) (code a) (\<rho> a))"

subsection \<open>Proposition 4.1: expression preservation\<close>

text \<open>The claim holds for every typed request, admissible or not. Validity is never used.\<close>

theorem expression_preservation:
  assumes "supported \<phi>" and "typed r"
  shows "eval \<phi> r \<longleftrightarrow> zeval (tau \<phi>) (enc r)"
  using assms
proof (induction \<phi>)
  case (Cmp a k c)
  have ra: "r a \<in> dom a" using Cmp.prems(2) by (simp add: typed_def)
  have c: "c \<in> dom a" using Cmp.prems(1) by simp
  show ?case
  proof (cases "k \<in> {Eq, Ne}")
    case True
    have "r a = c \<longleftrightarrow> code a (r a) = code a c"
      using inj_onD[OF code_inj] ra c by blast
    then show ?thesis using True by (auto simp: enc_def)
  next
    case False
    then have int: "isint a" using Cmp.prems(1) by simp
    obtain m where m: "r a = VI m" using int_dom[OF int] ra by blast
    obtain n where n: "c = VI n" using int_dom[OF int] c by blast
    have "code a (r a) = m" "code a c = n"
      using int_code[OF int] ra c m n by simp_all
    then show ?thesis using False m n by (cases k) (auto simp: enc_def)
  qed
qed auto

subsection \<open>Proposition 4.2: witness decoding\<close>

lemma enc_ranges: "typed r \<Longrightarrow> ranges (enc r)"
proof -
  assume "typed r"
  have "code a (r a) \<in> {lo a .. hi a}" for a
    using \<open>typed r\<close> code_image[of a] unfolding typed_def by blast
  then show ?thesis by (simp add: ranges_def enc_def)
qed

lemma range_in_image: "ranges \<rho> \<Longrightarrow> \<rho> a \<in> code a ` dom a"
  using code_image[of a] by (simp add: ranges_def)

lemma dec_typed: assumes "ranges \<rho>" shows "typed (dec \<rho>)"
  unfolding typed_def dec_def using inv_into_into[OF range_in_image[OF assms]] by simp

lemma enc_dec: assumes "ranges \<rho>" shows "enc (dec \<rho>) = \<rho>"
  unfolding enc_def dec_def using f_inv_into_f[OF range_in_image[OF assms]] by simp

end

text \<open>The validity predicate \<open>v\<close> uses the same grammar as rule conditions (Section 4.1).\<close>

locale request_space = encoding +
  fixes v :: "'a expr"
  assumes v_supported: "supported v"
begin

definition admissible :: "('a \<Rightarrow> val) \<Rightarrow> bool" where
  "admissible r \<longleftrightarrow> typed r \<and> eval v r"

text \<open>\<open>VR\<close>: the range constraints of all attributes and the encoded validity predicate.\<close>

definition VR :: "('a \<Rightarrow> int) \<Rightarrow> bool" where
  "VR \<rho> \<longleftrightarrow> ranges \<rho> \<and> zeval (tau v) \<rho>"

theorem witness_decoding:
  assumes "VR \<rho>"
  shows "admissible (dec \<rho>)" and "enc (dec \<rho>) = \<rho>"
proof -
  have r: "ranges \<rho>" and z: "zeval (tau v) \<rho>" using assms by (simp_all add: VR_def)
  show e: "enc (dec \<rho>) = \<rho>" using enc_dec[OF r] .
  have "typed (dec \<rho>)" using dec_typed[OF r] .
  moreover have "eval v (dec \<rho>)"
    using expression_preservation[OF v_supported \<open>typed (dec \<rho>)\<close>] e z by simp
  ultimately show "admissible (dec \<rho>)" by (simp add: admissible_def)
qed

subsection \<open>Theorem 4.1: conflict iff satisfiable\<close>

definition conflict :: "'e \<Rightarrow> 'e \<Rightarrow> 's \<Rightarrow> 's \<Rightarrow> 'a expr \<Rightarrow> 'a expr \<Rightarrow> bool" where
  "conflict e1 e2 s1 s2 \<phi>1 \<phi>2 \<longleftrightarrow>
     e1 \<noteq> e2 \<and> s1 \<noteq> s2 \<and> (\<exists>r. admissible r \<and> eval \<phi>1 r \<and> eval \<phi>2 r)"

text \<open>The query \<open>Q_ij\<close> of Section 4.4.\<close>

definition Q :: "'a expr \<Rightarrow> 'a expr \<Rightarrow> ('a \<Rightarrow> int) \<Rightarrow> bool" where
  "Q \<phi>1 \<phi>2 \<rho> \<longleftrightarrow> VR \<rho> \<and> zeval (tau \<phi>1) \<rho> \<and> zeval (tau \<phi>2) \<rho>"

lemma model_decodes_to_witness:
  assumes "supported \<phi>1" "supported \<phi>2" and "Q \<phi>1 \<phi>2 \<rho>"
  shows "admissible (dec \<rho>) \<and> eval \<phi>1 (dec \<rho>) \<and> eval \<phi>2 (dec \<rho>)"
proof -
  have vr: "VR \<rho>" using assms(3) by (simp add: Q_def)
  have adm: "admissible (dec \<rho>)" and e: "enc (dec \<rho>) = \<rho>"
    using witness_decoding[OF vr] by simp_all
  have t: "typed (dec \<rho>)" using adm by (simp add: admissible_def)
  show ?thesis
    using adm assms(3) e expression_preservation[OF assms(1) t] expression_preservation[OF assms(2) t]
    by (simp add: Q_def)
qed

theorem conflict_iff_sat:
  assumes "supported \<phi>1" "supported \<phi>2" and eligible: "e1 \<noteq> e2" "s1 \<noteq> s2"
  shows "conflict e1 e2 s1 s2 \<phi>1 \<phi>2 \<longleftrightarrow> (\<exists>\<rho>. Q \<phi>1 \<phi>2 \<rho>)"
proof
  assume "conflict e1 e2 s1 s2 \<phi>1 \<phi>2"
  then obtain r where r: "admissible r" "eval \<phi>1 r" "eval \<phi>2 r"
    by (auto simp: conflict_def)
  have t: "typed r" and val: "eval v r" using r(1) by (simp_all add: admissible_def)
  have "Q \<phi>1 \<phi>2 (enc r)"
    using enc_ranges[OF t] r expression_preservation[OF v_supported t]
      expression_preservation[OF assms(1) t] expression_preservation[OF assms(2) t] val
    by (simp add: Q_def VR_def)
  then show "\<exists>\<rho>. Q \<phi>1 \<phi>2 \<rho>" by blast
next
  assume "\<exists>\<rho>. Q \<phi>1 \<phi>2 \<rho>"
  then obtain \<rho> where "Q \<phi>1 \<phi>2 \<rho>" ..
  then show "conflict e1 e2 s1 s2 \<phi>1 \<phi>2"
    using model_decodes_to_witness[OF assms(1,2)] eligible by (auto simp: conflict_def)
qed

end

section \<open>The assumptions can be met: a small request space\<close>

text \<open>A role with three labels, a Boolean flag and an integer age in 18..99. This shows
  that the locale assumptions are consistent, so the theorems are not vacuous.\<close>

datatype attr = Role | Active | Age

fun ex_dom :: "attr \<Rightarrow> val set" where
  "ex_dom Role = {VE ''analyst'', VE ''auditor'', VE ''admin''}"
| "ex_dom Active = {VB False, VB True}"
| "ex_dom Age = VI ` {18 .. 99}"

fun ex_code :: "attr \<Rightarrow> val \<Rightarrow> int" where
  "ex_code Role (VE s) = (if s = ''analyst'' then 0 else if s = ''auditor'' then 1 else 2)"
| "ex_code Active (VB b) = (if b then 1 else 0)"
| "ex_code Age (VI n) = n"
| "ex_code _ _ = 0"

fun ex_lo :: "attr \<Rightarrow> int" where
  "ex_lo Age = 18"
| "ex_lo _ = 0"

fun ex_hi :: "attr \<Rightarrow> int" where
  "ex_hi Role = 2"
| "ex_hi Active = 1"
| "ex_hi Age = 99"

fun ex_isint :: "attr \<Rightarrow> bool" where
  "ex_isint Age = True"
| "ex_isint _ = False"

lemma int_0_2: "{0 .. 2 :: int} = {0, 1, 2}" by auto
lemma int_0_1: "{0 .. 1 :: int} = {0, 1}" by auto

interpretation example: encoding ex_dom ex_code ex_lo ex_hi ex_isint
proof
  fix a
  show "inj_on (ex_code a) (ex_dom a)"
    by (cases a) (auto simp: inj_on_def)
  show "ex_code a ` ex_dom a = {ex_lo a .. ex_hi a}"
    by (cases a) (auto simp: int_0_2 int_0_1 image_image)
next
  fix a n
  show "ex_isint a \<Longrightarrow> ex_dom a \<subseteq> range VI" by (cases a) auto
  show "ex_isint a \<Longrightarrow> VI n \<in> ex_dom a \<Longrightarrow> ex_code a (VI n) = n" by (cases a) auto
qed

text \<open>The example of Section 4.6: \<open>role = analyst\<close> and \<open>role = auditor\<close> never overlap.\<close>

lemma "\<not> (\<exists>r. eval (Cmp Role Eq (VE ''analyst'')) r \<and> eval (Cmp Role Eq (VE ''auditor'')) r)"
  by (rule sound_pruning[of Role "VE ''analyst''" _ _ "VE ''auditor''"]) auto

end
