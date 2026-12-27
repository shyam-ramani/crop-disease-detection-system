# Commercial use and permissions

For the project lead, the institution and a legal adviser. 26 December 2026.

> **Decision by the project lead:** Smart Crop Health **may** become a commercial product in the future.
>
> **This is a possibility, not an approval.** It does not allow anyone to collect field data, contact participants, train on new data, or sell or launch a product. This page is not legal advice.

## Three different steps

| Step | What it includes | What it does not include | Status |
| --- | --- | --- | --- |
| **1. Research** | Studying and testing the tool. Training a model only to learn from it. Publishing findings | Preparing something to sell | Approval not yet requested |
| **2. Product development** | Building, training and testing a version meant to be sold. Trials with a company | Offering it to customers | **Not approved** |
| **3. Commercial deployment** | Selling it, charging for a service, or giving it to users as part of a business | | **Not approved** |

A permission for one step never covers the next. If it is unclear which step an activity belongs to, treat it as the later one and ask.

**Free of charge is not the same as research.** A free app run by a business may still be commercial. A lawyer should say where the line is.

## Who must give permission

Each permission is separate. One person's yes does not replace another's.

| Who | What we need from them | Research | Product development | Commercial deployment | Status |
| --- | --- | --- | --- | --- | --- |
| **Institution** | Approval, and a decision on ownership, name and income | Approval of the pilot | New written approval | New written approval | Not requested |
| **Farmers** | Consent on the [form](../field-collection/FARMER_CONSENT_FORM.md) | Boxes 1 and 2 | Box 3 | Box 4 | Not asked; form not approved |
| **Photographers** | Rights in their photos ([agreement](../field-collection/COLLECTOR_AGREEMENT.md)) | First two boxes | Third box | Fourth box | Not asked; draft |
| **Experts** | Rights in their labels and comments ([Form 1](../expert-validation/REVIEWER_FORMS.md)); perhaps their employer's too | First two boxes | Third box | Fourth box | Not asked; draft |
| **Laboratory** | Use of its results ([requirements](LABORATORY_COLLABORATION_REQUIREMENTS.md)) | Written agreement | Written agreement | Written agreement | Not asked |
| **Dataset owners** | Clear licence for the public photos | See below | See below | See below | **2 of 4 disease datasets unclear** |
| **Owners of the starting models** | Clear terms for the ImageNet weights | Lawyer to check | Lawyer to check | Lawyer to check | **Unclear** |
| **Owners of the texts we cite** | Lawyer to say whether permission is needed for our summaries | See below | See below | See below | Not checked |
| **Team members** | Agreement on who owns the code and models; also student and employment rules | To be decided | To be decided | To be decided | No agreement recorded |
| **Future app users** | Terms and consent for photos that they upload | Outside this phase | Needed | Needed | Not started |

## What today's models learned from

V1 and V2 are different models trained on photos from the same four datasets. No model was changed for this page. Counts are from the project's training lists; the V1 lists include altered copies of photos.

| Part | Training photos | Open question |
| --- | --- | --- |
| V1 cotton | 4,592 | **1,608 (35%)** come from dataset t9hgvk2h9p |
| V1 groundnut | 6,656 | **2,376 (36%)** come from dataset x6x5jkk873 |
| V2 cotton | 2,275 | **787 (35%)** come from dataset t9hgvk2h9p |
| V2 groundnut | 3,326 | **1,186 (36%)** come from dataset x6x5jkk873 |
| V2 crop check (the step that recognises cotton, groundnut or neither) | 10,435 | The same 1,973 photos (19%), and 1,648 from PlantDoc, a set collected from the web |
| All of them | Started from ImageNet weights | See below |

| Source | What we found | Before product development |
| --- | --- | --- |
| [b3jy2p6k8w](https://doi.org/10.17632/b3jy2p6k8w.2) and [22p2vcbxfk](https://doi.org/10.17632/22p2vcbxfk.3) | Dataset pages say CC BY 4.0. We found no conflict | Give credit. Ask a lawyer to confirm |
| [t9hgvk2h9p](https://data.mendeley.com/datasets/t9hgvk2h9p/1) | Page says CC BY 4.0; a copy elsewhere says **non-commercial** | Ask the authors in writing |
| [x6x5jkk873](https://data.mendeley.com/datasets/x6x5jkk873/2) | Page says CC BY 4.0; the article's record says **non-commercial, no changes** | Ask the authors in writing |
| PlantDoc | [Its page](https://github.com/pratikkayal/PlantDoc-Dataset) says CC BY 4.0. Our earlier audit says its photos came from the web, so other people may own some of them | Lawyer to check |
| Other crop, soil and object photos | Our records say CC BY 4.0 or CC0. We did not check them again for this page | Check each page again, and give credit |
| ImageNet starting weights | The [library's own notice](https://github.com/pytorch/vision#pre-trained-model-license) says that models may carry terms from their training data, and that the user must check. The [ImageNet agreement](https://image-net.org/accessagreement) speaks of **non-commercial research and educational** use. We saw only a search extract of that agreement, because the page did not open | Lawyer to check, or train from a source with clear terms |

**Unclear does not mean forbidden.** It means that nobody should assume permission. If an answer is no, a product would need new models trained without that source. V1 and V2 would stay as they are, for research.

## The knowledge base

Of 67 sources, 57 state no open licence, 4 are CC BY 4.0, and 6 carry non-commercial terms, a stricter notice or "all rights reserved". Our entries are summaries in our own words with links. **Ask a lawyer** whether that is enough for a product. Before any sale, an expert must also approve the entries, and pesticide information must be checked against current labels.

## Clauses that need approval

Nobody has approved any of these. We do not claim that they meet the law.

| Clause | Where | Institution | Lawyer |
| --- | --- | --- | --- |
| "It may become a product or service that is sold. That has not been decided or approved" | Consent form; expert, collector and laboratory papers | Yes | Yes |
| "Photos and plant details" includes labels and laboratory results | Consent form | | Yes |
| Boxes 3 and 4: developing and selling a product | Consent form, collector agreement, Form 1 | Yes | Yes |
| What a farmer, expert or collector receives | Same papers | Yes | Yes |
| No sale of photos, and none to a company, without a new agreement | Consent form | Yes | Yes |
| Deletion period, and how long the signed form is kept | Consent form | Yes | Yes |
| Finished models cannot forget | Consent form | | Yes |
| Publishing licence, when commercial use is refused | Consent form | Yes | Yes |
| Who owns photos, labels and models | Collector agreement, Form 1, laboratory agreement | Yes | Yes |
| Use of the institution's name | Approval request | Yes | |

Legal questions on withdrawal, deletion, retention, anonymisation and sharing are on the [data protection page](DATA_PROTECTION_REQUIREMENTS.md#questions-for-a-lawyer).

## Rules until someone approves more

1. Everything we do is research. Say so, and mention the possible product.
2. Do not write "approved for commercial use" or "commercially licensed" about any data or model.
3. Keep every permission with its data. An empty or unclear answer means no.
4. A yes from farmers does not start product development. The institution, the rights holders and the project lead must agree too.
5. Use only photos marked `commercial_deployment` in anything that will be sold. Photos marked `product_development` may be used only in trials that are never sold.

> **A problem to plan for:** a model cannot separate what it learned. If one product model is trained with `product_development` photos, it cannot later be sold on the strength of the other photos. Any model meant for sale should be trained from the start only on photos that allow sale.

## Before product development could start

- [ ] Institution's written approval for this step
- [ ] Written answers from the authors of the two unclear datasets
- [ ] Legal advice on ImageNet weights, PlantDoc and the knowledge sources
- [ ] Farmer, collector, expert and laboratory permissions for this step
- [ ] Agreement on who owns the code, models and data
- [ ] A new, separate decision by the project lead
