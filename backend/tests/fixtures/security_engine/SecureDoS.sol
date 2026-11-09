// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract SecureDoS {
    mapping(address => uint256) public claimableAmounts;
    uint256[] public dynamicRecords;

    // NEGATIVE: Pull-over-push payment pattern
    function claimReward() external {
        uint256 amount = claimableAmounts[msg.sender];
        require(amount > 0, "No claimable");
        claimableAmounts[msg.sender] = 0;
        (bool s, ) = msg.sender.call{value: amount}("");
        require(s, "Transfer failed");
    }

    // NEGATIVE: Bounded iteration with offset and limit
    function processRecordsPaginated(uint256 offset, uint256 limit) external view returns (uint256 sum) {
        uint256 end = offset + limit;
        if (end > dynamicRecords.length) end = dynamicRecords.length;
        for (uint i = offset; i < end; i++) {
            sum += dynamicRecords[i];
        }
    }
}
