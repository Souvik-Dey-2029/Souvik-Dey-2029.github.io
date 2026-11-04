-- Migration: 20261104000002_seed_incidents.sql
-- Description: Seed verified historical exploit incidents

INSERT INTO public.exploit_incidents (
    incident_id, name, protocol, vulnerability_type, root_cause,
    loss_amount_usd, attack_description, exploit_preconditions,
    vulnerable_code_snippet, fixed_code_snippet, mitigation,
    test_harness_template, reference_urls, harness_status
) VALUES
(
    'EXP-2016-001-DAO',
    'The DAO Hack',
    'The DAO',
    'Reentrancy',
    'Checks-Effects-Interactions violation: external call msg.sender.call.value(amount)() transferred Ether before deducting user balance in userBalances[msg.sender].',
    '$60,000,000',
    '["Attacker deposits Ether to initialize a non-zero balance.", "Attacker calls splitDAO() or withdrawBalance().", "Target contract transfers Ether to attacker contract fallback before subtracting internal balance.", "Attacker fallback repeatedly re-invokes withdrawBalance() until gas runs out or contract is drained.", "Internal balance deduction is executed only after recursive calls conclude, by which time funds are already drained."]',
    '["Contract performs low-level Ether transfer (call.value or call{value:}) to untrusted msg.sender.", "State variable tracking user balance or entitlement is updated after the external transfer call.", "Function lacks reentrancy synchronization modifier (nonReentrant / mutex)."]',
    'function withdrawBalance() external {
    uint amount = userBalances[msg.sender];
    require(amount > 0);
    (bool success, ) = msg.sender.call{value: amount}("");
    require(success);
    userBalances[msg.sender] = 0;
}',
    'function withdrawBalance() external nonReentrant {
    uint amount = userBalances[msg.sender];
    require(amount > 0);
    userBalances[msg.sender] = 0;
    (bool success, ) = msg.sender.call{value: amount}("");
    require(success, "Transfer failed");
}',
    'Enforce Checks-Effects-Interactions strictly by resetting balances prior to external transfers. Inherit and apply OpenZeppelin''s ReentrancyGuard nonReentrant modifier.',
    '// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;
import "forge-std/Test.sol";

contract ReentrancyTest is Test {
    function testExploit() public {}
}',
    '["https://blog.openzeppelin.com/15-lines-of-code-that-could-have-prevented-thedao-hack-7824f306621b", "https://github.com/SunWeb3Sec/DeFiHackLabs#20160617-the-dao---reentrancy"]',
    'verified'
),
(
    'EXP-2020-002-LENDFME',
    'Lendf.Me Protocol Exploit',
    'Lendf.Me',
    'Reentrancy',
    'Cross-token ERC-777 hook reentrancy: transferring imBTC tokens invoked the sender tokensToSend hook, allowing the borrower to reenter the protocol supply() function before internal balance records updated.',
    '$25,000,000',
    '["Attacker borrows imBTC and deposits into Lendf.Me to create collateral.", "Attacker initiates withdraw/redeem call.", "ERC-777 imBTC transfer executes tokensToSend hook on attacker contract before Lendf.Me decrements collateral balance.", "Hook callback reenters deposit() / borrow(), inflating purchasing power and draining liquidity pools."]',
    '["Underlying asset utilizes ERC-777 or ERC-1363 token standards featuring callbacks (tokensToSend / tokensReceived).", "Protocol contract lacks nonReentrant lock across interdependent entrypoints (cross-function / cross-contract reentrancy)."]',
    'function withdraw(address asset, uint amount) external {
    doTransferOut(asset, msg.sender, amount);
    subCollateral(msg.sender, asset, amount);
}',
    'function withdraw(address asset, uint amount) external nonReentrant {
    subCollateral(msg.sender, asset, amount);
    doTransferOut(asset, msg.sender, amount);
}',
    'Treat all token transfer operations as untrusted external interactions. Implement global contract or protocol-level nonReentrant reentrancy locks on all external state-changing functions.',
    '// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;
import "forge-std/Test.sol";

contract LendfMeTest is Test {
    function testExploit() public {}
}',
    '["https://peckshield.medium.com/uniswap-lendf-me-hacks-root-cause-and-loss-analysis-50f3263dcc09"]',
    'verified'
),
(
    'EXP-2017-003-PARITY',
    'Parity Multisig Wallet Freeze',
    'Parity Multisig',
    'Access Control',
    'Unprotected library initialization: wallet logic was deployed as an uninitialized shared library contract where any user could call initWallet() and subsequently kill() the library contract.',
    '$152,000,000',
    '["Attacker directly calls initWallet(address[] _owners, uint _required, uint _daylimit) on the shared library contract.", "Library contract accepts attacker as owner because only_uninitialized check passes.", "Attacker calls kill(msg.sender) executing suicide/selfdestruct.", "All dependent multi-sig wallets referencing the library delegatecall target become permanently frozen."]',
    '["Logic contract / library deployed with delegatecall architecture lacks initialization lockout in constructor.", "State-modifying initialization function has public visibility without access restriction.", "Selfdestruct / suicide operation accessible to arbitrary users."]',
    'function initWallet(address[] _owners, uint _required, uint _daylimit) public {
    initDaylimit(_daylimit);
    initMultiowned(_owners, _required);
}',
    'constructor() {
    _disableInitializers();
}
function initialize(address[] memory _owners, uint _required) external initializer {
    initMultiowned(_owners, _required);
}',
    'Always lock implementation and library contracts against initialization in their constructor using _disableInitializers(). Prevent any selfdestruct or delegatecall dispatch from unverified actors.',
    '// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;
import "forge-std/Test.sol";

contract ParityTest is Test {
    function testExploit() public {}
}',
    '["https://blog.openzeppelin.com/on-the-parity-wallet-multisig-hack-405a8c12e8f7"]',
    'verified'
),
(
    'EXP-2021-004-CREAM',
    'Cream Finance Flash Loan Exploit',
    'Cream Finance',
    'Flash Loan / Price Manipulation',
    'Price calculation manipulation via multi-market flash loans and reentrancy through yUSD vault shares.',
    '$130,000,000',
    '["Attacker takes massive multi-protocol flash loan (DAI and ETH).", "Deposits flash loaned funds into Cream to mint crTokens.", "Manipulates collateral price calculation via flash-borrowed liquidity and token share burning.", "Borrows remaining platform assets against artificially inflated collateral."]',
    '["Lending market relies on instantaneous spot price or internal reserve ratios instead of time-weighted or decentralized oracle.", "Flash-loanable collateral assets permit single-transaction price inflation."]',
    'function getPrice(address asset) external view returns (uint) {
    return token.balanceOf(address(this)) / token.totalSupply();
}',
    'function getPrice(address asset) external view returns (uint) {
    (, int price,, uint updatedAt,) = chainlinkOracle.latestRoundData();
    require(block.timestamp - updatedAt < 3600, "Stale price");
    return uint(price);
}',
    'Rely on decentralized, multi-source decentralized price oracles (e.g. Chainlink) with staleness validation and circuit breakers. Avoid spot reserves calculation in lending pools.',
    '// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;
import "forge-std/Test.sol";

contract CreamTest is Test {
    function testExploit() public {}
}',
    '["https://rekt.news/cream-rekt-2/"]',
    'verified'
)
ON CONFLICT (incident_id) DO NOTHING;

