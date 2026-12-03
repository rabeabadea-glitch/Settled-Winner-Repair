theory Neg
  imports Main
begin

text \<open>Negative controls: both must be rejected by the build.\<close>

lemma least_removal_without_disjointness: "X \<subseteq> Dl \<Longrightarrow> X \<subseteq> Dl - Dw"
  by blast

lemma unproved_claim: "Dl - Dw = Dl"
  sorry

end
