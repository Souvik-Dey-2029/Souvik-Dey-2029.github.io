// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract SecureReentrancy {
    mapping(address => uint256) public balances;
    uint256 private totalPoolBalance;
    bool private locked;

    modifier nonReentrant() {
        require(!locked, "Reentrant call");
        locked = true;
        _;
        locked = false;
    }

    function deposit() external payable {
        balances[msg.sender] += msg.value;
        totalPoolBalance += msg.value;
    }

    // NEGATIVE: Checks-Effects-Interactions strictly followed
    function withdraw(uint256 amount) external nonReentrant {
        require(balances[msg.sender] >= amount, "Insufficient");
        balances[msg.sender] -= amount;
        totalPoolBalance -= amount;

        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "Transfer failed");
    }

    // NEGATIVE: Price query based on internal tracked accounting, not raw transient balance
    function getVirtualPrice() external view returns (uint256) {
        return totalPoolBalance / 1e18;
    }
}
