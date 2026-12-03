"""Build the extended regulatory corpus (v2) from the thesis corpus (v1), without changing v1.

usage: py -I -B make_extended_corpus.py <v1 cross_source_corpus.xml> <out xml>

v1 text is copied byte for byte. New rules are inserted only:
  - at the end of existing Policy elements (new GDPR and INTERNAL rules), and
  - as seven new Policy elements (new sources) before </PolicySet>.
Every new rule cites its clause in its Description. Each translation is the researcher's own reading,
not legal advice; the "ungoverned" variants deliberately drop a legal exception, as in v1.

New conflict families (one planted conflict each):
  F8  MiFID II Art. 16(7) record retention         vs GDPR Art. 17(1) erasure           (communications)
  F9  PSD2 Art. 97(1) strong customer authentication vs internal one-click payment rule
  F10 31 CFR 1010.430(d) BSA 5-year retention       vs CCPA s.1798.105 right to delete
  F11 GDPR Art. 5(1)(c) data minimisation (v1 rule) vs ISO/IEC 27001:2022 A.8.15 logging
  F12 internal blanket ban on self-service reads    vs GDPR Art. 15 (v1 rule), itself overridden by AMLD Art. 39
      -> a three-source chain: the winner of one conflict is the loser of another (tests K1, selection order)
  F13 internal rule showing full card numbers       vs PCI DSS Req 3.3 masking (v1 rule)
      -> the internal rule lies wholly inside the PCI rule, so resolving it empties it (tests K2, retirement)
  F14 NIS2 Art. 23 incident notification            vs GDPR Art. 6 transfer restriction (v1 rule)
  F15 RTS 2018/389 Art. 34 TPP identification       vs PSD2 Art. 67 account-information access
Governed variants (exception kept, provably conflict-free) exist for F8, F9, F10, F11, F14, F15.
"""
import sys
from pathlib import Path

V1, OUT = Path(sys.argv[1]), Path(sys.argv[2])
STR, INT = 'http://www.w3.org/2001/XMLSchema#string', 'http://www.w3.org/2001/XMLSchema#integer'
CAT = {'action': 'urn:oasis:names:tc:xacml:3.0:attribute-category:action',
       'resource': 'urn:oasis:names:tc:xacml:3.0:attribute-category:resource',
       'subject': 'urn:oasis:names:tc:xacml:1.0:subject-category:access-subject',
       'env': 'urn:oasis:names:tc:xacml:3.0:attribute-category:environment'}
ATTR = {  # short name -> (AttributeId, category); the first ten exist in v1
    'action': ('urn:oasis:names:tc:xacml:1.0:action:action-id', 'action'),
    'record_type': ('urn:corp:resource:record-type', 'resource'),
    'contains_pii': ('urn:corp:resource:contains-pii', 'resource'),
    'legal_hold': ('urn:corp:resource:under-legal-hold', 'resource'),
    'role': ('urn:corp:subject:role', 'subject'),
    'str_flag': ('urn:corp:resource:str-flag', 'resource'),
    'documented_purpose': ('urn:corp:env:documented-purpose', 'env'),
    'retention_age_years': ('urn:corp:resource:retention-age-years', 'resource'),
    'legal_basis': ('urn:corp:env:legal-basis', 'env'),
    'sole_factor': ('urn:corp:env:sole-factor', 'env'),
    'sca_exemption': ('urn:corp:env:sca-exemption', 'env'),      # new in v2
    'qwac_valid': ('urn:corp:subject:qualified-certificate-valid', 'subject'),  # new in v2
}


def match(a, v):
    aid, cat = ATTR[a]
    return f'''        <AnyOf>
          <AllOf>
            <Match MatchId="urn:oasis:names:tc:xacml:1.0:function:string-equal">
              <AttributeValue DataType="{STR}">{v}</AttributeValue>
              <AttributeDesignator AttributeId="{aid}"
                  Category="{CAT[cat]}"
                  DataType="{STR}" MustBePresent="true"/>
            </Match>
          </AllOf>
        </AnyOf>
'''


def condition(a, op, n):
    aid, cat = ATTR[a]
    fn = {'lt': 'integer-less-than', 'gt': 'integer-greater-than', 'ge': 'integer-greater-than-or-equal'}[op]
    return f'''      <Condition>
        <Apply FunctionId="urn:oasis:names:tc:xacml:1.0:function:{fn}">
          <Apply FunctionId="urn:oasis:names:tc:xacml:1.0:function:integer-one-and-only">
            <AttributeDesignator AttributeId="{aid}"
                Category="{CAT[cat]}"
                DataType="{INT}" MustBePresent="true"/>
          </Apply>
          <AttributeValue DataType="{INT}">{n}</AttributeValue>
        </Apply>
      </Condition>
'''


def rule(rid, effect, comment, desc, eqs, cond=None):
    body = ''.join(match(a, v) for a, v in eqs)
    c = condition(*cond) if cond else ''
    return f'''
    <!-- v2 {comment} -->
    <Rule RuleId="{rid}" Effect="{effect}">
      <Description>{desc}</Description>
      <Target>
{body}      </Target>
{c}    </Rule>
'''


def policy(pid, desc, rules):
    return f'''
  <!-- ================================================================ -->
  <!-- v2: {pid} -->
  <!-- ================================================================ -->
  <Policy PolicyId="{pid}"
      RuleCombiningAlgId="urn:oasis:names:tc:xacml:3.0:rule-combining-algorithm:deny-overrides"
      Version="1.0">
    <Description>{desc}</Description>
    <Target/>
{''.join(rules)}  </Policy>
'''


ADD_TO_EXISTING = {
    'GDPR': [
        rule('GDPR-17-erase-communications-ungoverned', 'Permit', 'F8 ungoverned',
             'GDPR Art. 17(1): erasure of recorded client communications that contain personal data. Translation drops the Art. 17(3)(b) exception for legal retention obligations.',
             [('action', 'erase'), ('record_type', 'trade-communication'), ('contains_pii', 'true')]),
        rule('GDPR-17-erase-orders-governed', 'Permit', 'F8 governed',
             'GDPR Art. 17(1) with Art. 17(3)(b) preserved: erasure of order records only when no legal retention hold applies.',
             [('action', 'erase'), ('record_type', 'order-record'), ('contains_pii', 'true'), ('legal_hold', 'false')]),
    ],
    'INTERNAL': [
        rule('INT-one-click-payment', 'Permit', 'F9 ungoverned',
             'Internal product rule: customers may initiate card-not-present payments with the one-click flow. Translation ignores PSD2 strong customer authentication.',
             [('role', 'customer'), ('action', 'initiate-payment'), ('record_type', 'payment-order')]),
        rule('INT-one-click-payment-governed', 'Permit', 'F9 governed',
             'Internal one-click rule limited to transactions that qualify for an SCA exemption (Delegated Regulation (EU) 2018/389 Art. 16, low-value transactions).',
             [('role', 'customer'), ('action', 'initiate-payment'), ('record_type', 'low-value-payment'), ('sca_exemption', 'true')]),
        rule('INT-no-customer-file-self-service', 'Deny', 'F12 (chain)',
             'Internal rule: customers may not read their own customer file through self-service. Conflicts with GDPR Art. 15, which is itself overridden by AMLD Art. 39 when a suspicious transaction report is filed.',
             [('role', 'data-subject'), ('action', 'read'), ('record_type', 'customer-file'), ('contains_pii', 'true')]),
        rule('INT-support-full-pan', 'Permit', 'F13 (retirement)',
             'Legacy internal rule: support agents may display full card numbers. It lies wholly inside the PCI DSS Req 3.3 masking rule.',
             [('role', 'support-agent'), ('action', 'display-full-pan'), ('record_type', 'cardholder-data')]),
        rule('INT-hr-update-leave', 'Permit', 'benign',
             'Internal rule: HR managers may update leave requests. No source restricts it.',
             [('role', 'hr-manager'), ('action', 'write'), ('record_type', 'leave-request')]),
    ],
}

NEW_POLICIES = [
    policy('MIFID2', 'Rules translated from Directive 2014/65/EU (MiFID II).', [
        rule('MIFID2-16-7-retain-communications', 'Deny', 'F8 ungoverned',
             'MiFID II Art. 16(7): records of telephone conversations and electronic communications relating to transactions are kept for five years. Erasure is denied before five years.',
             [('action', 'erase'), ('record_type', 'trade-communication')], ('retention_age_years', 'lt', 5)),
        rule('MIFID2-16-6-retain-orders-governed', 'Deny', 'F8 governed',
             'MiFID II Art. 16(6) record keeping, expressed as a legal retention hold on order records.',
             [('action', 'erase'), ('record_type', 'order-record'), ('legal_hold', 'true')]),
        rule('MIFID2-compliance-review', 'Permit', 'benign',
             'MiFID II Art. 16(2) compliance function: compliance officers may read recorded communications.',
             [('role', 'compliance-officer'), ('action', 'read'), ('record_type', 'trade-communication')]),
    ]),
    policy('PSD2', 'Rules translated from Directive (EU) 2015/2366 (PSD2).', [
        rule('PSD2-97-require-sca', 'Deny', 'F9 ungoverned',
             'PSD2 Art. 97(1)(b): strong customer authentication is required when the payer initiates an electronic payment. A payment authenticated by a single factor is denied.',
             [('action', 'initiate-payment'), ('record_type', 'payment-order'), ('sole_factor', 'true')]),
        rule('PSD2-97-require-sca-governed', 'Deny', 'F9 governed',
             'PSD2 Art. 97(1)(b) with the RTS exemptions kept: single-factor low-value payments are denied only when no exemption applies.',
             [('action', 'initiate-payment'), ('record_type', 'low-value-payment'), ('sole_factor', 'true'), ('sca_exemption', 'false')]),
        rule('PSD2-67-ais-access', 'Permit', 'F15 ungoverned',
             'PSD2 Art. 67 with Art. 94(2): an account information service provider may read payment account data with the user\'s explicit consent. Translation ignores the identification duty of RTS Art. 34.',
             [('role', 'tpp'), ('action', 'read'), ('record_type', 'account-data'), ('legal_basis', 'true')]),
        rule('PSD2-67-ais-access-governed', 'Permit', 'F15 governed',
             'PSD2 Art. 67 with the RTS Art. 34 identification kept: access only with consent and a valid qualified certificate.',
             [('role', 'tpp'), ('action', 'read'), ('record_type', 'payment-account'), ('legal_basis', 'true'), ('qwac_valid', 'true')]),
        rule('PSD2-account-holder-read', 'Permit', 'benign',
             'PSD2 Art. 57: the payer receives information on executed payment transactions; account holders may read their payment account.',
             [('role', 'account-holder'), ('action', 'read'), ('record_type', 'payment-account')]),
    ]),
    policy('RTS_SCA', 'Rules translated from Commission Delegated Regulation (EU) 2018/389 (RTS on SCA and secure communication).', [
        rule('RTS-34-identify-tpp', 'Deny', 'F15 ungoverned',
             'RTS Art. 34: third-party providers identify themselves with qualified certificates. Access to account data without a valid certificate is denied.',
             [('role', 'tpp'), ('action', 'read'), ('record_type', 'account-data'), ('qwac_valid', 'false')]),
        rule('RTS-34-identify-tpp-governed', 'Deny', 'F15 governed',
             'RTS Art. 34 applied to payment accounts.',
             [('role', 'tpp'), ('action', 'read'), ('record_type', 'payment-account'), ('qwac_valid', 'false')]),
    ]),
    policy('BSA', 'Rules translated from the US Bank Secrecy Act regulations, 31 CFR Chapter X.', [
        rule('BSA-1010-430-retain-wire-records', 'Deny', 'F10 ungoverned',
             '31 CFR 1010.430(d) with 1010.410: funds-transfer records are retained for five years. Erasure is denied before five years.',
             [('action', 'erase'), ('record_type', 'wire-transfer-record')], ('retention_age_years', 'lt', 5)),
        rule('BSA-1010-430-retain-accounts-governed', 'Deny', 'F10 governed',
             '31 CFR 1010.430 record retention, expressed as a legal retention hold on consumer account records.',
             [('action', 'erase'), ('record_type', 'consumer-account-record'), ('legal_hold', 'true')]),
        rule('BSA-investigator-read-wires', 'Permit', 'benign',
             '31 CFR 1010.410: funds-transfer records are kept available; AML investigators may read them.',
             [('role', 'investigator'), ('action', 'read'), ('record_type', 'wire-transfer-record')]),
    ]),
    policy('CCPA', 'Rules translated from the California Consumer Privacy Act, Cal. Civ. Code s.1798.100 ff.', [
        rule('CCPA-105-delete-ungoverned', 'Permit', 'F10 ungoverned',
             'CCPA s.1798.105(a): a consumer may request deletion of personal information. Translation drops the s.1798.105(d) exceptions, including compliance with a legal obligation.',
             [('action', 'erase'), ('record_type', 'wire-transfer-record'), ('contains_pii', 'true')]),
        rule('CCPA-105-delete-governed', 'Permit', 'F10 governed',
             'CCPA s.1798.105(a) with the s.1798.105(d) legal-obligation exception kept: deletion only when no retention hold applies.',
             [('action', 'erase'), ('record_type', 'consumer-account-record'), ('contains_pii', 'true'), ('legal_hold', 'false')]),
        rule('CCPA-110-right-to-know', 'Permit', 'benign',
             'CCPA s.1798.110: consumers may know the personal information collected about them.',
             [('role', 'data-subject'), ('action', 'read'), ('record_type', 'consumer-account-record')]),
    ]),
    policy('ISO27001', 'Controls translated from ISO/IEC 27001:2022 Annex A.', [
        rule('ISO-8-15-log-admin-activity', 'Permit', 'F11 ungoverned',
             'ISO/IEC 27001:2022 A.8.15: logs that record activities are produced and kept. Translation logs all administrator activity, with or without personal data and documented purpose.',
             [('action', 'log'), ('record_type', 'admin-activity')]),
        rule('ISO-8-15-log-security-events-governed', 'Permit', 'F11 governed',
             'ISO/IEC 27001:2022 A.8.15 limited to security events with a documented logging purpose.',
             [('action', 'log'), ('record_type', 'security-event'), ('documented_purpose', 'true')]),
        rule('ISO-8-15-protect-logs', 'Deny', 'benign',
             'ISO/IEC 27001:2022 A.8.15: logs are protected; guests may not read administrator activity logs.',
             [('role', 'guest'), ('action', 'read'), ('record_type', 'admin-activity')]),
    ]),
    policy('NIS2', 'Rules translated from Directive (EU) 2022/2555 (NIS2).', [
        rule('NIS2-23-notify-incident', 'Permit', 'F14 ungoverned',
             'NIS2 Art. 23(1): significant incidents are notified to the CSIRT or competent authority. The GDPR transfer restriction does not recognise this duty.',
             [('action', 'transmit'), ('record_type', 'significant-incident-notification')]),
        rule('NIS2-23-early-warning-governed', 'Permit', 'F14 governed',
             'NIS2 Art. 23(4)(a) early warning, sent with a recorded legal basis (GDPR Art. 6(1)(c)).',
             [('action', 'transmit'), ('record_type', 'early-warning'), ('legal_basis', 'true')]),
        rule('NIS2-ciso-read', 'Permit', 'benign',
             'NIS2 Art. 20: management bodies oversee cybersecurity risk measures; the CISO may read incident notifications.',
             [('role', 'ciso'), ('action', 'read'), ('record_type', 'significant-incident-notification')]),
    ]),
]

text = V1.read_bytes().decode('utf-8')
nl = '\r\n' if '\r\n' in text else '\n'
for pid, rules in ADD_TO_EXISTING.items():
    start = text.index(f'<Policy PolicyId="{pid}"')
    end = text.index('  </Policy>', start)
    text = text[:end] + ''.join(rules).lstrip('\n').replace('\n', nl).replace('\r\r', '\r') + text[end:]
end = text.rindex('</PolicySet>')
text = text[:end] + ''.join(NEW_POLICIES).lstrip('\n').replace('\n', nl).replace('\r\r', '\r') + text[end:]
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_bytes(text.encode('utf-8'))
print('written', OUT, len(text), 'chars')
