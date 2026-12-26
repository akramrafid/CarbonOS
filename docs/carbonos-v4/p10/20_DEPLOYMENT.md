# 20. What a push sets off

Looked at **before** the first push of P10. Nothing was changed in any setting.

| Event | What happens | How known |
|---|---|---|
| Push to a branch other than `main`, or a draft pull request | Vercel builds a **preview**. GitHub runs the tests | 149 previews in the list of deployments; none of 277 deployments came to production from a branch `upgrade/**` |
| Push or merge to `main` | Vercel builds and publishes **production**, by itself | 128 production deployments. All but seven are commits of `main`; those seven are from May and June 2026 and their commits are no longer in the repository |
| GitHub workflows | Test only. None deploys | All files in `.github/workflows` read |
| `vercel.json` | Holds the framework and headers. It has no rule about branches | File read |

**So:** pushing `upgrade/carbonos-v4-p10` and opening a draft pull request creates previews and no production deployment. Merging into `main` would publish, and only the owner may do that.

**What stays open.** The settings inside Vercel cannot be read from here. The table rests on 277 past deployments. After each push the list is read again; the result is in [16](16_REGRESSION_AND_CI.md).

**For the owner.** To stop a merge from publishing by itself, change the production branch in Vercel or require an approval there. This was not done, because nobody allowed it.
