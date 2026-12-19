# Module 10: Crypto: how it works

## m10-l1 | Blockchain and Bitcoin in plain words | 8 min | blockchain, Bitcoin, mining, proof of work, nodes, halving, supply limit, consensus

### A shared ledger
A blockchain is a shared record book maintained by many computers instead of one company. Transactions are grouped into blocks, and each block is linked to the one before it with a cryptographic fingerprint. Changing an old block would change every later block, so it is very hard to rewrite history without controlling most of the network.

Nodes are computers that keep a copy of the ledger and check the rules. Miners on Bitcoin compete to add the next block using proof of work: they guess a number until a rare digital fingerprint appears. The winner gets new bitcoin and fees. This process is called mining and uses a lot of electricity.

### Bitcoin's rules
Bitcoin was created in 2009 as a peer-to-peer digital money with a fixed maximum supply of 21 million coins. New coins are issued to miners roughly every 10 minutes. About every four years, the reward is cut in half, an event called the halving. The last bitcoin is expected to be mined around 2140.

Bitcoin is not a company. It has no earnings, no CEO, and no dividend. Its price depends on demand from people and institutions who want to hold it, use it, or speculate on it. Scarcity alone does not make a price rise; if demand falls, the price can fall sharply, even though the supply is capped.

### What that means for you
Bitcoin trades 24 hours a day, every day, on crypto exchanges and other venues. It can be extremely volatile. It can also be lost forever if you lose your keys or send it to the wrong address. Owning bitcoin means holding a bearer asset: whoever controls the private key controls the coins.

### Key takeaways
- A blockchain is a shared, hard-to-change record maintained by many computers.
- Bitcoin has a fixed supply and no cash flows; its price depends on demand and sentiment.
- Be careful with keys and addresses. Mistakes are often irreversible.

## m10-l2 | Coins vs tokens and the crypto categories | 8 min | coins vs tokens, token, altcoin, smart contract, ERC-20, memecoin, NFT, crypto categories

### Coins vs tokens
A coin is the native asset of its own blockchain. Bitcoin (BTC) is the native coin of Bitcoin. Ether (ETH) is the native coin of Ethereum. Solana (SOL) is the native coin of Solana. Coins usually pay for network fees and reward validators or miners.

A token is created on an existing blockchain using a smart contract. Many tokens run on Ethereum, following standards such as ERC-20. A token can represent almost anything: a stablecoin pegged to the dollar, a governance vote, a claim on a service, a gaming item, or a meme. Tokens depend on the blockchain they live on. If you send a token to the wrong network or an incompatible address, it can be lost.

### The main categories
- Payment coins: Bitcoin and others designed to transfer value.
- Platform coins: ETH, SOL, and others that run smart contracts and pay network fees.
- Stablecoins: tokens designed to stay near a fixed value, usually $1. They are covered in Module 11.
- Utility and governance tokens: used for fees, discounts, votes, or access to a service. The value often depends on whether the service actually grows.
- Memecoins: tokens driven mostly by community, humor, and speculation. They can rise fast and fall to near zero. Treat them as entertainment money at most.
- NFTs: unique digital tokens that can represent art, collectibles, or memberships. They are not a diversified investment and can become illiquid.
- Wrapped and bridged assets: versions of an asset on another chain. They add smart-contract and bridge risk.

### Terms to be careful with
"Altcoin" simply means any coin other than Bitcoin. "Crypto" is a broad label, not an asset class with one risk level. Two tokens can share the same code but have completely different teams, supply, and holders. Always check the contract address, the network, and the official website before buying.

### Key takeaways
- Coins are native to their own blockchain; tokens are built on top of one.
- The category matters: a stablecoin, a platform coin, and a memecoin carry very different risks.
- Check the contract and the network. A wrong-network transfer can be permanent.

## m10-l3 | Ethereum, smart contracts, DeFi, and staking | 8 min | Ethereum, smart contract, DeFi, gas, Layer 2, staking, proof of stake, DEX, yield farming

### Ethereum and smart contracts
Ethereum is a programmable blockchain. A smart contract is code stored on the blockchain that runs automatically when conditions are met, like a vending machine. Developers use contracts to build apps for lending, trading, identity, gaming, and more. Ethereum's native coin, ether (ETH), pays for computation.

Every transaction costs gas, a fee paid to validators. Gas prices rise when the network is busy. Layer 2 networks, such as rollups, process transactions off the main chain and post a summary back, which can make them cheaper and faster. They also add their own risks.

### Proof of stake
Ethereum uses proof of stake. Validators lock, or stake, ETH as collateral and are chosen to propose and check blocks. Honest validators earn rewards; dishonest ones can lose some stake, called slashing. Staking rewards come from new issuance and fees, not from magic. The ETH price can fall far more than the staking yield pays.

Liquid staking lets you stake through a service and receive a token representing your staked ETH. That token can be used in other apps, which adds layers of smart-contract and counterparty risk. "Staking APY" is not a risk-free interest rate.

### DeFi
Decentralized finance (DeFi) uses smart contracts instead of banks. Decentralized exchanges (DEXs) let people trade from their own wallets. Lending protocols let people deposit collateral to borrow or lend. Stablecoins are often the cash of DeFi. Composability means apps can plug into each other, which is powerful and dangerous: one bug or bad loan can spread.

Risks include hacks, code bugs, oracle failures, liquidation, bridge exploits, governance attacks, and yields that are paid in a falling token. If a yield is very high, ask where the money comes from and who takes the loss when it stops.

### Key takeaways
- Ethereum runs smart contracts; gas is the fee for using the network.
- Proof of stake secures Ethereum; staking rewards do not protect you from price falls.
- DeFi removes some middlemen but adds code, liquidation, and bridge risks.

## m10-l4 | Wallets, keys, and safe custody | 8 min | wallet, private key, seed phrase, hardware wallet, hot wallet, cold storage, self custody, custodial wallet

### Keys, not coins in an app
A crypto wallet does not hold coins the way a bank holds dollars. Coins live on the blockchain. A wallet manages the keys that let you control them. A private key is a secret number that authorizes transfers. A public key, and the address derived from it, let others send you funds.

A seed phrase (recovery phrase) is a list of 12 or 24 words that can rebuild your private keys. Whoever knows the seed phrase controls the funds. No support agent, exchange, or friend needs it, ever. If someone asks for it, that is a scam.

### Custodial vs self-custody
A custodial wallet is run by a company, such as an exchange. You log in, and the company holds the keys. That is convenient, but you depend on the company's security and solvency. A non-custodial wallet puts the keys in your hands. You are the bank. That removes company risk but adds personal responsibility: lost seed, phishing, malware, and mistakes are on you.

Hot wallets are connected to the internet, often on a phone or browser extension, and are convenient for small amounts and daily use. Cold wallets, such as hardware wallets, keep keys offline. Buy hardware directly from the maker, set up your own PIN and seed phrase, and never share a screen or enter your seed into a computer or website.

### Backup and practice
Write the seed phrase on paper or metal and store it offline in more than one safe place. Do not store it as a photo, in cloud notes, in email, or in a password manager until you understand the risks. Test with a small transaction before sending a large amount. Double-check the full address, especially the first and last characters. For larger amounts, consider a multisig wallet that requires several approvals. If you lose both the device and the seed phrase, the funds are gone. That is the price of self-custody.

### Key takeaways
- The seed phrase controls the money. Never share it and never enter it into a website.
- Custodial wallets are convenient; self-custody gives control but removes the safety net.
- Back up offline, test small, and verify every address.

# Module 11: Crypto markets, stablecoins, and security

## m11-l1 | Crypto exchanges and market structure | 7 min | crypto exchange, CEX, DEX, order book, AMM, liquidity, proof of reserves, counterparty risk, 24/7 markets

### Centralized exchanges
A centralized exchange (CEX) is a company that runs an order book and often holds customer assets. It matches buyers and sellers, sets fees, and handles deposits and withdrawals. Centralized exchanges are usually easier for beginners, offer dollar deposits, and can be regulated as money services businesses. They also carry counterparty risk: if the exchange fails, is hacked, or freezes withdrawals, your assets may be stuck. Crypto held at an exchange is not protected by SIPC or FDIC.

Proof of reserves is a report showing that an exchange holds enough assets to cover liabilities. It is useful but is a snapshot, not a full audit; it does not prove the company is safe.

### Decentralized exchanges
A decentralized exchange (DEX) lets you trade directly from your wallet using smart contracts. Many use an automated market maker (AMM): a pool of two assets priced by a formula. You pay gas and a pool fee, and you can face slippage on large trades. DEXs are open 24/7 and do not require an account, but you are responsible for your keys and for checking the token contract. Fake tokens with copied names are common.

### How crypto markets differ
Crypto trades 24 hours a day, 7 days a week, with no closing bell and usually no circuit breakers. Volatility can be extreme on weekends when liquidity is thin. Prices differ slightly across exchanges, and arbitrage usually keeps them close. Many coins trade mainly against stablecoins or bitcoin rather than the dollar. That makes stablecoins and bitcoin deeply connected to the whole market.

### Key takeaways
- Exchanges trade convenience for counterparty risk. They are not insured like bank deposits.
- DEXs give you control but require you to verify tokens, networks, and contracts.
- Crypto is open 24/7; thin weekend liquidity can magnify moves.

## m11-l2 | Stablecoins and yield | 7 min | stablecoin, USDT, USDC, DAI, depeg, reserves, algorithmic stablecoin, yield, lending risk, TerraUSD

### What a stablecoin is
A stablecoin is a crypto token designed to stay close to a fixed value, usually the US dollar. It tries to combine the speed of crypto with the steadiness of cash. There are three main designs:
- Fiat-backed: a company holds cash, Treasury bills, or similar reserves and promises to redeem tokens for dollars. USDT and USDC are examples.
- Crypto-backed: the stablecoin is backed by other crypto assets held in excess, with smart contracts managing liquidations. DAI is an example.
- Algorithmic: code and market incentives try to keep the peg, often with no full reserve. TerraUSD (UST) collapsed in 2022 and lost almost all its value. This design is extremely fragile.

### Reserves and depeg risk
A stablecoin is only as good as its reserves and the promise to redeem. Read the issuer's reserve reports: what backs the token, who holds the reserves, and how quickly can you cash out? A stablecoin can "depeg" and trade below $1 if confidence breaks, redemptions surge, or reserves are frozen or insufficient. In 2023, USDC briefly fell below $1 after disclosing that some reserves were at a failed bank. It later regained its peg, but the scare was real.

Stablecoins are not FDIC-insured bank deposits. Holding them adds issuer, regulatory, and smart-contract risk. For short-term safety, an insured bank account is usually safer.

### Where does yield come from?
When a platform offers 8%, 15%, or "safe" 20% on stablecoins, that money comes from somewhere: lending, leverage, trading fees, or a token subsidy. Lending to risky borrowers, putting deposits into leveraged strategies, or relying on a promoter can end badly. Celsius, Voyager, and BlockFi were crypto lenders that failed in 2022 and froze customer funds. High yield is a warning sign, not a free lunch. US Treasury bills are a useful comparison for a low-risk dollar yield; check current rates on TreasuryDirect or FRED.

### Key takeaways
- Stablecoins aim for a fixed price but can depeg, and they are not FDIC-insured.
- High stablecoin yield comes from real risk. Ask who borrows, how, and what happens if it fails.
- Read reserve reports and understand the issuer before holding large amounts.

## m11-l3 | Tokenomics, valuation, and altcoin risk | 8 min | tokenomics, circulating supply, fully diluted valuation, FDV, token unlocks, inflation, altcoins, Bitcoin dominance, valuation

### Supply matters
Crypto prices are set by supply and demand. Unlike a stock, a crypto protocol can usually create more tokens by rules written in code. Learn these terms:
- Circulating supply: tokens available to trade now.
- Total supply: tokens that exist or are expected to exist, minus burned tokens.
- Maximum supply: the hard cap, if one exists.
- Market cap: price times circulating supply.
- Fully diluted valuation (FDV): price times total or maximum supply.

If FDV is far above market cap, a lot of new supply may come to market. Unlocks are scheduled releases of tokens to team members, investors, or a treasury. A large unlock can create selling pressure even when the project is working well. Read the vesting schedule and note unlock dates.

### What gives a token value?
There is no single formula. Some tokens are money-like and benefit from adoption and scarcity (Bitcoin). Some are platform assets used to pay fees and secure a network (ETH, SOL). Some earn fee revenue or have buybacks or burns. Some are useful only if the network grows. Memecoins have value only because people agree they do, which can vanish quickly.

Useful questions: What fees does the network collect? Who pays them? How much goes to token holders? Is activity real or boosted by incentives, airdrops, and wash trading? On-chain data can help, but "total value locked" and "transactions" can be gamed.

### Altcoin risk
Altcoins as a group are smaller, less liquid, and more volatile than Bitcoin. Many have little real usage and depend on hype. Their prices are often driven by narratives, listings, influencer posts, and leverage. Bitcoin dominance is the share of total crypto market value held by Bitcoin; when it rises, money is usually moving toward Bitcoin and away from altcoins. That is a sentiment gauge, not a rule.

A serious learning rule is to size any speculative crypto position so a 100% loss would be unpleasant but not damaging. Most altcoins have a realistic path to zero.

### Key takeaways
- Market cap differs from FDV; future unlocks can dilute holders.
- Real fee revenue and demand matter more than follower counts.
- Altcoins can be highly correlated and can go to zero. Size them as speculative money.

## m11-l4 | Scams, hacks, and account security | 8 min | crypto scam, phishing, pig butchering, rug pull, wallet drainer, approval phishing, SIM swap, security, recovery scam

### Common crypto scams
- Fake support and phishing: a message says your account is locked or a wallet needs "validation." The link leads to a fake site or asks for your seed phrase.
- Giveaway and airdrop scams: "Send 1 ETH and receive 2 back" or "claim your free airdrop" by connecting your wallet and approving a transaction.
- Approval phishing and wallet drainers: you sign a permission that lets a malicious contract move your tokens. Fake NFT and airdrop sites are common traps.
- Address poisoning: scammers send tiny transactions from look-alike addresses so you copy the wrong address from your history. Always verify the full address.
- Rug pulls: a new token's developers take the liquidity and disappear. Memecoins and tiny DeFi projects are high risk.
- Pump-and-dump groups: paid "signal" groups buy a low-volume coin, hype it, then sell to followers. You are the exit liquidity.
- Pig butchering (romance or friendship investment scams): a patient stranger on social media, dating apps, or a "wrong number" builds trust, then shows fake profits on a fake platform and pushes you to send more.
- Fake jobs and recruiters: a "great remote job" asks you to buy crypto, receive transfers, or pay a training fee.
- Recovery scams: after you lose money, someone offers to get it back for an upfront fee. They may be the same criminals.

### Hacks and account security
Exchanges get hacked; bridges and smart contracts get exploited; SIM swaps take over phone numbers. Use passkeys or an authenticator app rather than SMS two-factor where possible. Use a unique email and password for crypto accounts. Keep most savings in cold storage. Revoke old wallet approvals you do not need. Do not download wallet apps from links; use the official app store listing or the maker's verified site. Buy hardware wallets from the maker, not a reseller.

### If you are targeted
Stop all payments. Do not pay a fee to withdraw or recover funds. Change passwords, revoke approvals, and move remaining assets if your wallet is compromised. Report to the platform, your bank, and the FBI IC3 (https://www.ic3.gov) or FTC (https://reportfraud.ftc.gov). Keep screenshots and transaction IDs. You can paste a suspicious message after /scam for a warning-sign check.

### Key takeaways
- Never share a seed phrase. No legitimate service needs it.
- Verify links, addresses, approvals, and app sources yourself. Slow down when someone is rushing you.
- Stop payments immediately if something feels wrong, and ignore paid "recovery" offers.

# Module 12: Portfolio, taxes, and psychology

## m12-l1 | Building your plan and sizing positions | 8 min | investment plan, asset allocation, position sizing, dollar cost averaging, lump sum, core satellite, risk

### Write a simple policy
Before you buy anything, write a one-page investing policy. Include:
- My goals and when I need the money
- My emergency fund and debts
- How much I can invest each month without touching it
- My target mix of stocks, bonds, cash, and crypto
- The largest share I will allow in one stock or coin
- How often I will review and rebalance
- What I will not do: borrow to invest, use leverage, trade on tips, check prices every hour

This is your plan. It should fit on one page and be boring enough to follow in a bad year. It is education, not personal advice.

### Core and satellites
A common structure is a broad, low-cost core plus small satellites. For example, a long-term learner might keep most of the portfolio in broad index funds, a smaller part in high-quality bonds or cash, and at most a tiny slice in individual stocks or crypto. The exact mix depends on goals and comfort with risk. The core keeps you diversified; the satellites let you learn without risking everything.

### Position sizing
Position sizing decides how much one idea can hurt you. Use /size to check. A simple rule is 1-5% for a single speculative stock or crypto idea. At 5%, a 100% loss costs 5% of the portfolio. At 25%, it costs a quarter. The right cap depends on your total plan, but small sizes let you be wrong and keep learning.

### Regular investing and lump sums
Investing a fixed amount at regular intervals is called dollar-cost averaging (DCA). It reduces the worry of buying at a bad moment and builds the habit. If you receive a large sum, investing it all at once has historically worked out better about two-thirds of the time in rising markets, but spreading it over several months can be easier emotionally. Either way, do not leave cash uninvested for years out of fear.

### Key takeaways
- Write a simple policy before you invest.
- Keep a diversified core and size satellites so a big loss is survivable.
- Regular automatic investing builds the habit and reduces timing stress.

## m12-l2 | Rebalancing and reviewing your portfolio | 6 min | rebalancing, portfolio review, asset allocation, rebalancing bands, benchmarking, performance, patience

### What rebalancing is
Rebalancing brings your portfolio back to your target mix. If stocks rise and become 80% of your portfolio when your target was 70%, you sell some stocks and buy bonds. If stocks fall, you buy stocks at lower prices. Rebalancing is a discipline that forces you to sell what went up and buy what went down.

You can rebalance on a schedule (once a year) or when the mix drifts by a set amount, such as 5 percentage points. Use new contributions to buy underweight assets first to reduce taxes and trading costs. In a taxable account, selling winners can create capital gains tax. In a tax-sheltered account, rebalancing is easier.

### Review the plan, not the noise
Review your portfolio quarterly or after a big life change. Check whether your goals, income, or time horizon changed, and whether the funds still do what you expect. Compare your return with a fair benchmark, such as a simple mix of index funds with the same stock and bond split. Underperforming for a year is normal. A diversified portfolio will almost always trail the hottest asset of the year.

### Common mistakes
- Checking prices every day and feeling the urge to act
- Selling in a panic after a fall
- Chasing last year's best fund or stock
- Changing the plan after every headline
- Adding more products without understanding the ones you own
- Confusing a good outcome with a good decision

### Write it down
Keep a short journal of reviews: the date, what changed, and why you did or did not act. A year later, you will learn more from your own notes than from any forecast.

### Key takeaways
- Rebalance with new money or once a year; do not over-trade.
- Review goals and holdings, not daily prices.
- A fair benchmark and a written journal keep you honest.

## m12-l3 | US taxes for investing and crypto | 9 min | taxes, capital gains, short term, long term, dividends, cost basis, wash sale, tax loss harvesting, 1099, IRS, crypto tax

### Not tax advice
This lesson is general education, not tax or legal advice. Tax laws and dollar limits change. Check IRS.gov or a qualified tax professional for your situation. The same applies to state taxes.

### Stocks and funds
When you sell an investment for more than its cost basis (what you paid, including adjustments), you have a capital gain. If you sell for less, you have a capital loss. Short-term gains are from assets held one year or less and are generally taxed at your ordinary income rates. Long-term gains are from assets held more than one year and are generally taxed at lower 0%, 15%, or 20% rates, depending on taxable income. Higher-income investors may also owe the 3.8% net investment income tax.

Dividends are taxable when paid. Qualified dividends get long-term capital gains rates if holding and other rules are met. Ordinary dividends, most REIT dividends, and interest are taxed at ordinary rates. Retirement accounts like 401(k)s and IRAs shelter investments from yearly tax, but withdrawals are taxed under the account's rules.

### Wash-sale rule
If you sell a stock, bond, or fund at a loss and buy a substantially identical security 30 days before or after the sale, the loss is disallowed for tax purposes. The disallowed loss is added to the basis of the new shares. The rule applies to stocks and securities. Crypto is treated as property for US federal tax, and the wash-sale rule generally does not apply directly to crypto, though this is an area where proposals and rules can change. Verify the current law.

### Crypto taxes
The IRS treats virtual currency as property. Taxable events generally include selling crypto for dollars, trading one crypto for another, spending crypto on goods, and receiving staking rewards, airdrops, or mining income. Receiving income is usually taxed at ordinary rates based on the value when received, and that becomes your cost basis. Later sales produce capital gain or loss. Stablecoins are generally treated the same way.

Keep records of date, amount, value, fees, and wallet or exchange. Exchanges issue Forms 1099-DA for digital asset transactions; older forms such as 1099-B, 1099-DIV, and 1099-INT still apply to other investments. You may need Form 8949. Cost basis methods must be consistent; specific identification can matter but requires records.

### Tax-loss harvesting
You can sell a losing investment to offset gains and up to $3,000 of ordinary income per year against other income, with excess losses carried forward. For stocks and funds, watch the wash-sale rule. Never let taxes alone drive a bad investment. Keep records for at least several years, and pay estimated taxes if you owe enough.

### Key takeaways
- Holding more than one year usually lowers the tax rate on gains.
- Crypto is property: trading one coin for another is generally taxable.
- Keep detailed records and check current IRS rules or ask a tax professional.

## m12-l4 | Psychology, hype, and getting help | 8 min | psychology, biases, FOMO, hype, pump and dump, fiduciary, financial adviser, checklist, discipline

### Your brain is not built for investing
Humans evolved to react to danger and follow the crowd. In markets that shows up as:
- FOMO (fear of missing out): buying because the price is rising and others seem rich.
- Herding: trusting the crowd more than evidence.
- Confirmation bias: looking for facts that support what you already believe.
- Overconfidence: thinking you are better than average at predicting prices.
- Recency bias: assuming the last few months will continue.
- Anchoring: fixating on the price you paid or a target price.
- Loss aversion: feeling a loss about twice as strongly as a gain, which can make you sell winners too early and hold losers too long.
- Revenge trading: trying to win back a loss with bigger, faster bets.

### Spotting hype
Hype often uses the same playbook: guaranteed returns, urgency, a secret edge, a paid promoter who does not disclose the payment, anonymous founders, price-only arguments, and "this time is different." If someone says a coin is "about to explode" and invites you to a group or a special platform, assume you are the product. Real research is slow and often concludes "I don't know" or "this is not for me."

### Build a system
Use a written checklist, size positions small, wait 24 hours before acting on a hot idea, and write a pre-mortem: "It is one year later and this investment failed. Why?" Review your journal and judge the process, not only the result. Sleep and boring habits protect your money better than clever trades.

### Getting help
Advisers come in different forms. A fiduciary must put your interests first. A fee-only adviser is paid by you, not by commissions. A broker or insurance agent may earn commissions on products they sell, which is a conflict of interest. Before working with anyone, check FINRA BrokerCheck and SEC records, ask how they are paid, and ask for the plan in writing. For taxes, use a CPA or enrolled agent. Never hand your accounts or seed phrases to a stranger who found you online.

### Key takeaways
- FOMO, herding, and overconfidence cause expensive mistakes.
- Hype follows a playbook. Slow down and look for conflicts.
- Prefer fiduciaries and fee-only help, and verify credentials before sharing anything.
